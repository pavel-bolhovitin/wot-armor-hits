# -*- coding: utf-8 -*-
"""BattleCollector: the battles of the session in the store (store/battles.BattleStore): the battle the player enters
(store/battle.py), the other collectors add their records to it (current_battle.py); writes its file.

- g_playerEvents.onAvatarReady: the player entered a battle or started a replay: a new Battle in the store, with the
  player's avatar as it is then, and a new event log.
- arena.onPeriodChange: the arena's period (waiting, prebattle, battle, after battle): when the battle period and the
  after battle period started are the battle's start and end.
- g_playerEvents.onRoundFinished: the battle's winner and how it ended.
- g_playerEvents.onAvatarBecomeNonPlayer: the player left the battle: its file is written.
- serviceChannel.onChatMessageReceived: the battle results the server sends when a battle ends, also of a battle the
  player left before its end, by the battle's id, of any battle in the store: its file is written again.

A battle's file is written only when isSaved(arenaGuiType) tells (the battleModes setting), never for a replay: it would
write over the file of the battle played.
"""
import logging
import time

import BattleReplay
import BigWorld
from PlayerEvents import g_playerEvents
from chat_shared import SYS_MESSAGE_TYPE
from constants import ARENA_PERIOD
from messenger.proto.events import g_messengerEvents

from gui.mods.sagtary_armor_hits.collect.current_battle import currentBattle
from gui.mods.sagtary_armor_hits.store.battle import Battle, battle, battleResults, roundFinished
from gui.mods.sagtary_armor_hits.store.battle_file import BattleFileError

_logger = logging.getLogger('sagtary.armor_hits')


class BattleCollector(object):

    def __init__(self, store, files, eventLog, isSaved):
        # store: store/battles.BattleStore; files: store/battle_file.BattleFiles; eventLog: event_log.EventLog;
        # isSaved(arenaGuiType): whether the battles of the kind are written to their files.
        self._store = store
        self._files = files
        self._log = eventLog
        self._isSaved = isSaved
        # The arena of the battle the player is in, None out of battle.
        self._arena = None

    def install(self):
        g_playerEvents.onAvatarReady += self._onAvatarReady
        g_playerEvents.onRoundFinished += self._onRoundFinished
        g_playerEvents.onAvatarBecomeNonPlayer += self._onAvatarBecomeNonPlayer
        g_messengerEvents.serviceChannel.onChatMessageReceived += self._onServiceMessage

    def uninstall(self):
        g_messengerEvents.serviceChannel.onChatMessageReceived -= self._onServiceMessage
        g_playerEvents.onAvatarBecomeNonPlayer -= self._onAvatarBecomeNonPlayer
        g_playerEvents.onRoundFinished -= self._onRoundFinished
        g_playerEvents.onAvatarReady -= self._onAvatarReady
        self._stopFollowing()
        self._log.stop()

    def _onAvatarReady(self):
        # The player entered a battle or started a replay.
        player = BigWorld.player()
        record = battle(
            arenaUniqueID=player.arenaUniqueID,
            arenaTypeID=player.arenaTypeID,
            arenaGuiType=player.arenaGuiType,
            arenaBonusType=player.arenaBonusType,
            playerVehicleID=player.playerVehicleID,
            team=player.team,
            isReplay=BattleReplay.isPlaying(),
        )
        self._log.start(record['arenaUniqueID'], record['isReplay'])
        self._log.write('onAvatarReady', record)
        self._store.add(Battle(record))
        self._stopFollowing()
        self._arena = player.arena
        if self._arena is not None:
            self._arena.onPeriodChange += self._onPeriodChange

    def _onPeriodChange(self, arenaPeriod, periodEndTime, periodLength, periodAdditionalInfo, *args):
        # The arena's period changed. The battle's start when the battle period comes, its end when the after battle
        # period comes. The server tells when a period ends and how long it is by its clock (BigWorld.serverTime); the
        # start by the PC's clock (time.time) is read now, with the server's one.
        self._log.write('onPeriodChange', {
            'period': arenaPeriod,
            'periodEndTime': periodEndTime,
            'periodLength': periodLength,
            'periodAdditionalInfo': periodAdditionalInfo,
        })
        current = currentBattle(self._store)
        if current is None:
            return
        start = periodEndTime - periodLength
        if arenaPeriod == ARENA_PERIOD.BATTLE:
            current.record['startServerTime'] = start
            current.record['startedAt'] = time.time() - (BigWorld.serverTime() - start)
        elif arenaPeriod == ARENA_PERIOD.AFTERBATTLE:
            current.record['endServerTime'] = start

    def _onRoundFinished(self, winnerTeam, reason, *args):
        # The battle the player is in finished: who won, how it ended.
        record = roundFinished(winnerTeam=winnerTeam, reason=reason)
        self._log.write('onRoundFinished', record)
        current = currentBattle(self._store)
        if current is not None:
            current.record['roundFinished'] = record

    def _onAvatarBecomeNonPlayer(self, *args):
        # The player left the battle or the replay; the avatar is still the player here.
        self._log.write('onAvatarBecomeNonPlayer', {})
        self._stopFollowing()
        current = currentBattle(self._store)
        if current is not None:
            self._save(current)

    def _onServiceMessage(self, clientID, message):
        # A message of the service channel: the battle results of a battle in the store. The channel's event passes an
        # error on to the client, and its other listeners would miss the message.
        try:
            if message is None or message.type != SYS_MESSAGE_TYPE.battleResults.index() or not message.data:
                return
            data = message.data
            resulted = self._store.get(data.get('arenaUniqueID'))
            if resulted is None:
                return
            self._log.write('battleResults', data)
            resulted.record['battleResults'] = battleResults(isWinner=data.get('isWinner'))
            self._save(resulted)
        except Exception:
            _logger.exception('collect: cannot keep the battle results')

    def _stopFollowing(self):
        if self._arena is not None:
            self._arena.onPeriodChange -= self._onPeriodChange
            self._arena = None

    def _save(self, saved):
        # The battle's file (store/battle.Battle), when its kind is kept in files; never for a replay.
        if saved.record['isReplay'] or not self._isSaved(saved.record['arenaGuiType']):
            return
        try:
            self._files.write(saved)
        except BattleFileError as error:
            _logger.warning('collect: %s', error)
