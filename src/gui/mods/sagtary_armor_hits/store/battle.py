# -*- coding: utf-8 -*-
"""Battle: one battle in memory, as its file keeps it (battle_file.py): its record "battle" and its arrays, each array
in the order its calls came (the tracers: of each shell's first call, tracers.py). A battle is made with its id only; the rest comes later, by its methods, as the events of
the battle come. A new entity is one more array of it: in __init__, a method that adds to it, in toDict.

The record "battle" changes as the battle goes: the player's avatar when it is ready, the battle's start and end, how
it ended for the recorder's team; each is None until it comes. The recorder, whose client records the battle, is in
"players" (players.py), as each player of the battle: the only array changed in place; their vehicles are in
"vehicles" (vehicles.py)."""
from collections import OrderedDict

from gui.mods.sagtary_armor_hits.store.tracers import tracer


class TeamResult(object):
    # How a battle ended for the recorder's team (the client's PLAYER_TEAM_RESULT, gui.battle_results.settings).
    WIN = 'win'
    LOSE = 'lose'
    DRAW = 'draw'


class Battle(object):
    __slots__ = ('_record', '_players', '_vehicles', '_hits', '_tracers', '_tracerOf')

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
            ('isReplay', None),         # BattleReplay.isPlaying(): a replay watched, not a battle played
            ('teamResult', None),       # setTeamResult: TeamResult, how the battle ended for the recorder's team
        ))
        self._players = []              # players.player, the recorder first
        self._vehicles = []             # vehicles.vehicle
        self._hits = []                 # hits.shotHit, hits.explosionHit
        self._tracers = []              # tracers.tracer, in the order of their first calls
        self._tracerOf = {}             # shotID: its tracer in _tracers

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
    def teamResult(self):
        return self._record['teamResult']

    @property
    def recorder(self):
        # The recorder's record (players.player); None when the battle has none.
        for known in self._players:
            if known.get('isRecorder'):
                return known
        return None

    @property
    def playerIds(self):
        # The battlePlayerId of each player of the battle, in the order met.
        return [known['battlePlayerId'] for known in self._players]

    def setAvatar(self, arenaTypeID, arenaGuiType, isReplay):
        # The player's avatar (BigWorld.player()) when it is ready (g_playerEvents.onAvatarReady).
        self._record.update((
            ('arenaTypeID', arenaTypeID),
            ('arenaGuiType', arenaGuiType),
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
        # How the battle ended for the recorder's team: TeamResult.
        self._record['teamResult'] = teamResult

    def setPlayer(self, player):
        # player: players.player, as the client knows the player now. A new player is added; one met before keeps its
        # record, with the values known now: a value the client does not know (None) never takes the place of one
        # known, an empty one ('', 0) only of one empty too. A record without isRecorder leaves it as it is.
        battlePlayerId = player['battlePlayerId']
        for known in self._players:
            if known['battlePlayerId'] == battlePlayerId:
                for name, value in player.items():
                    if value is not None and (value or not known.get(name)):
                        known[name] = value
                return
        self._players.append(player)

    def lastVehicle(self, playerId):
        # The player's vehicle added last (vehicles.vehicle); None when the battle has none of the player.
        for known in reversed(self._vehicles):
            if known['playerId'] == playerId:
                return known
        return None

    def addVehicle(self, vehicle):
        # vehicle: vehicles.vehicle, a vehicle of a player of the battle.
        self._vehicles.append(vehicle)

    def addHit(self, hit):
        # hit: hits.shotHit or hits.explosionHit.
        self._hits.append(hit)

    def addTracerEvent(self, shotID, event):
        # event: tracers.showTracer, tracers.stopTracer or tracers.explodeProjectile, a call of the shell shotID; it
        # goes after the shell's calls come before, in a new tracer when it is the shell's first.
        known = self._tracerOf.get(shotID)
        if known is None:
            known = self._tracerOf[shotID] = tracer(shotID)
            self._tracers.append(known)
        known['events'].append(event)

    def toDict(self):
        # The battle as its file keeps it (battle_file.py).
        return OrderedDict((
            ('battle', self._record),
            ('players', self._players),
            ('vehicles', self._vehicles),
            ('hits', self._hits),
            ('tracers', self._tracers),
        ))
