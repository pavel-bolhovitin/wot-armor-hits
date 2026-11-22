# -*- coding: utf-8 -*-
"""BattleCollector: the battle the player is in (store/battle.py) and its BattleData, which the other collectors add
their records to (current); writes its file.

- g_playerEvents.onAvatarReady: the player entered a battle or started a replay: a new BattleData, with the player's
  avatar as it is then, and a new event log. The same battle again (a reconnect, the same arenaUniqueID) goes on with
  what it has.
- arena.onPeriodChange: the arena's period (waiting, prebattle, battle, after battle): when the battle period and the
  after battle period started are the battle's start and end.
- g_playerEvents.onRoundFinished: the battle's winner and how it ended.
- g_playerEvents.onAvatarBecomeNonPlayer: the player left the battle: its file is written.
- serviceChannel.onChatMessageReceived: the battle results the server sends when a battle ends, also of a battle the
  player left before its end: its file is written again.

The battle stays after the player left it, until the next one starts, for its results. Its file is written only when
isSaved(arenaGuiType) tells (the battleModes setting), never for a replay: it would write over the file of the battle
played.
"""
import logging
import time

import BattleReplay
import BigWorld
from PlayerEvents import g_playerEvents
from chat_shared import SYS_MESSAGE_TYPE
from constants import ARENA_PERIOD
from messenger.proto.events import g_messengerEvents

from gui.mods.sagtary_armor_hits.collect.plain import plain
from gui.mods.sagtary_armor_hits.store.battle import battle, roundFinished
from gui.mods.sagtary_armor_hits.store.battle_data import BattleData
from gui.mods.sagtary_armor_hits.store.battle_file import BattleFileError

_logger = logging.getLogger('sagtary.armor_hits')


class BattleCollector(object):

    def __init__(self, files, eventLog, isSaved):
        # files: store/battle_file.BattleFiles; eventLog: event_log.EventLog; isSaved(arenaGuiType): whether the
        # battles of the kind are written to their files.
        self._files = files
        self._log = eventLog
        self._isSaved = isSaved
        # The last battle (BattleData), None before the first one; the arena of the battle the player is in, None out
        # of battle.
        self._data = None
        self._arena = None

    def current(self):
        # The BattleData of the battle the player is in; None out of battle.
        data = self._data
        if data is None or data.battle['arenaUniqueID'] != getattr(BigWorld.player(), 'arenaUniqueID', None):
            return None
        return data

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
        if self._data is None or self._data.battle['arenaUniqueID'] != record['arenaUniqueID']:
            self._log.start(record['arenaUniqueID'], record['isReplay'])
            self._data = BattleData(record)
        # Else a reconnect: the same battle goes on.
        self._log.write('onAvatarReady', record)
        self._stopFollowing()
        self._arena = player.arena
        if self._arena is not None:
            self._arena.onPeriodChange += self._onPeriodChange
            # The period the arena is in: the player may come in after the battle started (a reconnect).
            self._keepPeriodStart(self._arena.period, self._arena.periodEndTime, self._arena.periodLength)

    def _onPeriodChange(self, arenaPeriod, periodEndTime, periodLength, periodAdditionalInfo, *args):
        # The arena's period changed.
        self._log.write('onPeriodChange', {
            'period': arenaPeriod,
            'periodEndTime': periodEndTime,
            'periodLength': periodLength,
            'periodAdditionalInfo': periodAdditionalInfo,
        })
        self._keepPeriodStart(arenaPeriod, periodEndTime, periodLength)

    def _keepPeriodStart(self, arenaPeriod, periodEndTime, periodLength):
        # The battle's start when the battle period comes, its end when the after battle period comes. The server
        # tells when a period ends and how long it is by its clock (BigWorld.serverTime); the start by the PC's clock
        # (time.time) is read now, with the server's one. The first one stays: a reconnect tells the same again.
        if self._data is None:
            return
        battle = self._data.battle
        start = periodEndTime - periodLength
        if arenaPeriod == ARENA_PERIOD.BATTLE and battle['startServerTime'] is None:
            battle['startServerTime'] = start
            battle['startedAt'] = time.time() - (BigWorld.serverTime() - start)
        elif arenaPeriod == ARENA_PERIOD.AFTERBATTLE and battle['endServerTime'] is None:
            battle['endServerTime'] = start

    def _onRoundFinished(self, winnerTeam, reason, *args):
        # The battle the player is in finished: who won, how it ended.
        record = roundFinished(winnerTeam=winnerTeam, reason=reason)
        self._log.write('onRoundFinished', record)
        if self._data is not None:
            self._data.battle['roundFinished'] = record

    def _onAvatarBecomeNonPlayer(self, *args):
        # The player left the battle or the replay.
        self._log.write('onAvatarBecomeNonPlayer', {})
        self._stopFollowing()
        self._save()

    def _onServiceMessage(self, clientID, message):
        # A message of the service channel: the battle results of the battle. The channel's event passes an error on
        # to the client, and its other listeners would miss the message.
        try:
            if message is None or message.type != SYS_MESSAGE_TYPE.battleResults.index() or not message.data:
                return
            data = message.data
            if self._data is None or self._data.battle['arenaUniqueID'] != data.get('arenaUniqueID'):
                return
            self._log.write('battleResults', data)
            self._data.battle['battleResults'] = plain(data)
            self._save()
        except Exception:
            _logger.exception('collect: cannot keep the battle results')

    def _stopFollowing(self):
        if self._arena is not None:
            self._arena.onPeriodChange -= self._onPeriodChange
            self._arena = None

    def _save(self):
        # The battle's file, when its kind is kept in files; never for a replay.
        data = self._data
        if data is None or data.battle['isReplay'] or not self._isSaved(data.battle['arenaGuiType']):
            return
        try:
            self._files.write(data)
        except BattleFileError as error:
            _logger.warning('collect: %s', error)
