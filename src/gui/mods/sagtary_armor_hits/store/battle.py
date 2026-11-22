# -*- coding: utf-8 -*-
"""Battle: one battle in memory, as its file keeps it (battle_file.py): its record "battle" and its arrays, each array
in the order its calls came. A battle is made with its id only; the rest comes later, by its methods, as the events of
the battle come. A new entity is one more array of it: in __init__, a method that adds to it, in toDict.

The record "battle" changes as the battle goes: the player's avatar when it is ready, the battle's start and end, how
it ended for the player's team; each is None until it comes."""
from collections import OrderedDict


class TeamResult(object):
    # How a battle ended for the player's team (the client's PLAYER_TEAM_RESULT, gui.battle_results.settings).
    WIN = 'win'
    LOSE = 'lose'
    DRAW = 'draw'


class Battle(object):
    __slots__ = ('_record', '_hits', '_tracers')

    def __init__(self, arenaUniqueID):
        # arenaUniqueID: the battle on the server, its key in the store (battles.py).
        self._record = OrderedDict((
            # The battle's start and end (setStart, setEnd): when the arena's battle period
            # (constants.ARENA_PERIOD.BATTLE) and after battle period (AFTERBATTLE) started, the server's periodEndTime
            # minus periodLength (ClientArena, arena.onPeriodChange); None when the player left before it. The other
            # records' times are by the server's clock too (BigWorld.serverTime); startedAt ties it to the PC's clock.
            ('startedAt', None),        # the battle's start by the PC's clock (time.time), Unix time in seconds: read
                                        # with the server's clock when the battle period comes
            ('startServerTime', None),  # the battle's start by the server's clock
            ('endServerTime', None),    # the battle's end by the server's clock
            ('arenaUniqueID', arenaUniqueID),
            # The player's avatar (BigWorld.player()) when it is ready (setAvatar):
            ('arenaTypeID', None),      # the map and its gameplay
            ('arenaGuiType', None),     # constants.ARENA_GUI_TYPE
            ('playerVehicleID', None),  # the player's arena vehicleID (in a replay, the one recorded)
            ('team', None),             # the player's team
            ('isReplay', None),         # BattleReplay.isPlaying(): a replay watched, not a battle played
            ('teamResult', None),       # setTeamResult: TeamResult, how the battle ended for the player's team
        ))
        self._hits = []                 # hits.shotHit, hits.explosionHit
        self._tracers = []              # tracers.showTracer, tracers.stopTracer, tracers.explodeProjectile

    @property
    def arenaUniqueID(self):
        return self._record['arenaUniqueID']

    @property
    def arenaGuiType(self):
        return self._record['arenaGuiType']

    @property
    def isReplay(self):
        return self._record['isReplay']

    @property
    def team(self):
        return self._record['team']

    @property
    def teamResult(self):
        return self._record['teamResult']

    def setAvatar(self, arenaTypeID, arenaGuiType, playerVehicleID, team, isReplay):
        # The player's avatar (BigWorld.player()) when it is ready (g_playerEvents.onAvatarReady).
        self._record.update((
            ('arenaTypeID', arenaTypeID),
            ('arenaGuiType', arenaGuiType),
            ('playerVehicleID', playerVehicleID),
            ('team', team),
            ('isReplay', isReplay),
        ))

    def setStart(self, startServerTime, startedAt):
        # The battle's start: by the server's clock, and by the PC's one, Unix time in seconds.
        self._record['startServerTime'] = startServerTime
        self._record['startedAt'] = startedAt

    def setEnd(self, endServerTime):
        # The battle's end, by the server's clock.
        self._record['endServerTime'] = endServerTime

    def setTeamResult(self, teamResult):
        # How the battle ended for the player's team: TeamResult.
        self._record['teamResult'] = teamResult

    def addHit(self, hit):
        # hit: hits.shotHit or hits.explosionHit.
        self._hits.append(hit)

    def addTracer(self, tracer):
        # tracer: tracers.showTracer, tracers.stopTracer or tracers.explodeProjectile.
        self._tracers.append(tracer)

    def toDict(self):
        # The battle as its file keeps it (battle_file.py).
        return OrderedDict((
            ('battle', self._record),
            ('hits', self._hits),
            ('tracers', self._tracers),
        ))
