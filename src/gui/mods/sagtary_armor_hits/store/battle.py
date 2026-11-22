# -*- coding: utf-8 -*-
"""The battle: one record a battle file, the player's avatar when the battle starts. The only record that changes
later: its start and end, its round's end, its battle results.

Battle: one battle in memory, as its file keeps it: its record and its arrays, each array in the order the calls
came. A new entity is one more array of it, in __init__ and toDict."""
from collections import OrderedDict

from gui.mods.sagtary_armor_hits.store.record import record

BATTLE_FIELDS = (
    # The battle's start and end: when the arena's battle period (constants.ARENA_PERIOD.BATTLE) and after battle
    # period (AFTERBATTLE) started, the server's periodEndTime minus periodLength (ClientArena, arena.onPeriodChange);
    # None when the player left before it. The other records' times are by the server's clock too
    # (BigWorld.serverTime); startedAt ties it to the PC's clock.
    ('startedAt', None),        # the battle's start by the PC's clock (time.time), Unix time in seconds: read with the
                                # server's clock when the battle period comes
    ('startServerTime', None),  # the battle's start by the server's clock
    ('endServerTime', None),    # the battle's end by the server's clock
    # The player's avatar (BigWorld.player()) when it is ready (g_playerEvents.onAvatarReady):
    ('arenaUniqueID', 0),       # the battle on the server
    ('arenaTypeID', 0),         # the map and its gameplay
    ('arenaGuiType', 0),        # constants.ARENA_GUI_TYPE
    ('arenaBonusType', 0),      # constants.ARENA_BONUS_TYPE
    ('playerVehicleID', 0),     # the player's arena vehicleID (in a replay, the one recorded)
    ('team', 0),                # the player's team
    ('isReplay', False),        # BattleReplay.isPlaying(): a replay watched, not a battle played
    ('roundFinished', None),    # g_playerEvents.onRoundFinished: {ROUND_FINISHED_FIELDS}; None until it comes
    ('battleResults', None),    # the battle results of the service channel: {BATTLE_RESULTS_FIELDS}; None until they
                                # come
)

ROUND_FINISHED_FIELDS = (       # g_playerEvents.onRoundFinished
    ('winnerTeam', 0),          # INT8: the team that won, 0 for a draw
    ('reason', 0),              # UINT8: constants.FINISH_REASON
)

BATTLE_RESULTS_FIELDS = (       # the data of the service channel's message SYS_MESSAGE_TYPE.battleResults
    ('isWinner', None),         # the player's team: 1 won, 0 a draw, -1 lost
)


def battle(**values):
    return record(BATTLE_FIELDS, values)


def roundFinished(**values):
    return record(ROUND_FINISHED_FIELDS, values)


def battleResults(**values):
    return record(BATTLE_RESULTS_FIELDS, values)


class Battle(object):
    __slots__ = ('record', 'hits', 'tracers')

    def __init__(self, battleRecord):
        self.record = battleRecord  # battle()
        self.hits = []              # hits.shotHit, hits.explosionHit
        self.tracers = []           # tracers.showTracer, tracers.stopTracer, tracers.explodeProjectile

    def toDict(self):
        # The battle as its file keeps it (battle_file.py).
        return OrderedDict((
            ('battle', self.record),
            ('hits', self.hits),
            ('tracers', self.tracers),
        ))
