# -*- coding: utf-8 -*-
"""BattleCollector: the battles of the session in the store (store/battles.BattleStore): the battle the player enters
(store/battle.py), the other collectors add their records to it (current_battle.py); writes its file.

- g_playerEvents.onAvatarReady: the player entered a battle or started a replay: a new Battle in the store, with the
  player's avatar as it is then, its recorder, the player, and the other players of the arena's list (players.py),
  each with its vehicle (vehicles.py), and a new event log.
- arena.onPeriodChange: the arena's period (waiting, prebattle, battle, after battle): when the battle period and the
  after battle period started are the battle's start and end.
- g_playerEvents.onRoundFinished: the battle's winner: the battle's team result, when it has none yet.
- g_playerEvents.onAvatarBecomeNonPlayer: the player left the battle: its file is written.
- serviceChannel.onChatMessageReceived: the battle results the server sends when a battle ends, also of a battle the
  player left before its end (its round's end did not come), by the battle's id, of any battle in the store: their
  isWinner is the battle's team result, when it has none yet; its file is written again.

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
from gui.mods.sagtary_armor_hits.collect.players import readArenaPlayers, readPlayer
from gui.mods.sagtary_armor_hits.collect.vehicles import meetVehicle
from gui.mods.sagtary_armor_hits.store.battle import Battle, TeamResult
from gui.mods.sagtary_armor_hits.store.battle_file import BattleFileError

_logger = logging.getLogger('sagtary.armor_hits')

# The team result of the battle results' isWinner (messenger.formatters.service_channel.BattleResultsFormatter).
_IS_WINNER_TEAM_RESULTS = {1: TeamResult.WIN, 0: TeamResult.DRAW, -1: TeamResult.LOSE}


def _winnerTeamResult(winnerTeam, team):
    # The team result of the round's winner for the player's team, as the client tells it
    # (gui.battle_control.battle_constants.WinStatus.fromWinnerTeam): 0 is a draw.
    if winnerTeam == 0:
        return TeamResult.DRAW
    return TeamResult.WIN if winnerTeam == team else TeamResult.LOSE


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
        entered = Battle(player.arenaUniqueID)
        entered.setAvatar(
            arenaTypeID=player.arenaTypeID,
            arenaGuiType=player.arenaGuiType,
            isReplay=BattleReplay.isPlaying(),
        )
        entered.setPlayer(readPlayer(player.arena, player.playerVehicleID, isRecorder=True))
        meetVehicle(entered, player.arena, player.playerVehicleID)
        readArenaPlayers(entered, player.arena)
        self._log.start(entered.arenaUniqueID, entered.isReplay)
        self._log.write('onAvatarReady', {'battle': entered.toDict()['battle'], 'recorder': entered.recorder})
        self._store.add(entered)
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
            current.setStart(startServerTime=start, startedAt=time.time() - (BigWorld.serverTime() - start))
        elif arenaPeriod == ARENA_PERIOD.AFTERBATTLE:
            current.setEnd(endServerTime=start)

    def _onRoundFinished(self, winnerTeam, reason, *args):
        # The battle the player is in finished: who won.
        self._log.write('onRoundFinished', {'winnerTeam': winnerTeam, 'reason': reason})
        current = currentBattle(self._store)
        recorder = current.recorder if current is not None else None
        if recorder is not None and recorder['team'] is not None and current.teamResult is None:
            current.setTeamResult(_winnerTeamResult(winnerTeam, recorder['team']))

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
            teamResult = _IS_WINNER_TEAM_RESULTS.get(data.get('isWinner'))
            if resulted.teamResult is not None or teamResult is None:
                return
            resulted.setTeamResult(teamResult)
            self._save(resulted)
        except Exception:
            _logger.exception('collect: cannot keep the battle results')

    def _stopFollowing(self):
        if self._arena is not None:
            self._arena.onPeriodChange -= self._onPeriodChange
            self._arena = None

    def _save(self, saved):
        # The battle's file (store/battle.Battle), when its kind is kept in files; never for a replay.
        if saved.isReplay or not self._isSaved(saved.arenaGuiType):
            return
        try:
            self._files.write(saved)
        except BattleFileError as error:
            _logger.warning('collect: %s', error)
