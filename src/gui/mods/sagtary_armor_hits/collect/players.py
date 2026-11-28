# -*- coding: utf-8 -*-
"""The players of the battle the player is in (store/players.py): each player of the arena's list, the recorder first;
each with its vehicle (vehicles.py) whenever the player is read.

- g_playerEvents.onAvatarReady: the recorder, then each player of the arena's list, with the new battle (battle.py,
  readPlayer, readArenaPlayers).
- arena.onNewVehicleListReceived, onVehicleAdded, onVehicleUpdated: the client's list of the players changed (a player
  added; a player's platoon, name or clan; a respawn; a vehicle the fog of war hid): each player of the list is read
  again, a new one added. All of them: when a platoon is made (prebattleID), the arena tells only the player whose
  prebattleID changed, and the client gives its other players their number (squadIndex) without an event of their
  own. The client's arena data provider listens to the arena from before the mod, so it has the new numbers already.
- Vehicle.showDamageFromShot, showDamageFromExplosion: the two players of a hit are read again before the hit (hits.py,
  readHitPlayers): the client may know a vehicle the fog of war hides only by its entity, which a hit shows.
"""
import BigWorld
from PlayerEvents import g_playerEvents
from helpers import dependency
from skeletons.gui.battle_session import IBattleSessionProvider

from gui.mods.sagtary_armor_hits.collect.current_battle import currentBattle
from gui.mods.sagtary_armor_hits.collect.plain import plain
from gui.mods.sagtary_armor_hits.collect.vehicles import meetVehicle
from gui.mods.sagtary_armor_hits.store.players import player


def _platoon(vehicleID):
    # The number of the player's platoon in the team as the players panel shows it, 0 for none; None when not known.
    try:
        arenaDP = dependency.instance(IBattleSessionProvider).getArenaDP()
        return arenaDP.getVehicleInfo(vehicleID).squadIndex if arenaDP is not None else None
    except Exception:
        return None


def readPlayer(arena, vehicleID, isRecorder=False):
    # The player of the arena vehicleID as the client knows it now (store/players.player): from the arena's list and
    # the arena data provider; nothing known when the list has not the player.
    info = (arena.vehicles.get(vehicleID) if arena is not None else None) or {}
    return player(
        battlePlayerId=vehicleID,
        isRecorder=isRecorder,
        name=plain(info.get('name')),
        clanAbbrev=plain(info.get('clanAbbrev')),
        team=info.get('team'),
        platoon=_platoon(vehicleID) if info else None,
    )


def readArenaPlayers(battle, arena):
    # Each player of the arena's list and its vehicle to the battle, as the client knows them now, by vehicleID.
    if arena is None:
        return
    for vehicleID in sorted(arena.vehicles.keys()):
        battle.setPlayer(readPlayer(arena, vehicleID))
        meetVehicle(battle, arena, vehicleID)


def readHitPlayers(battle, targetPlayerId, attackerPlayerId):
    # The two players of a hit (the target, the attacker) and their vehicles to the battle, as the client knows them
    # now. An attacker the client does not tell (0) is none.
    arena = getattr(BigWorld.player(), 'arena', None)
    for battlePlayerId in (targetPlayerId, attackerPlayerId):
        if battlePlayerId:
            battle.setPlayer(readPlayer(arena, battlePlayerId))
            meetVehicle(battle, arena, battlePlayerId)


class PlayerCollector(object):

    def __init__(self, eventLog, store):
        # eventLog: event_log.EventLog; store: store/battles.BattleStore, the battle the player is in is there
        # (current_battle.py).
        self._log = eventLog
        self._store = store
        # The arena of the battle the player is in, None out of battle.
        self._arena = None

    def install(self):
        g_playerEvents.onAvatarReady += self._onAvatarReady
        g_playerEvents.onAvatarBecomeNonPlayer += self._onAvatarBecomeNonPlayer

    def uninstall(self):
        g_playerEvents.onAvatarBecomeNonPlayer -= self._onAvatarBecomeNonPlayer
        g_playerEvents.onAvatarReady -= self._onAvatarReady
        self._stopFollowing()

    def _onAvatarReady(self):
        # The player entered a battle or started a replay: its arena's list of the players is followed.
        self._stopFollowing()
        self._arena = BigWorld.player().arena
        if self._arena is not None:
            self._arena.onNewVehicleListReceived += self._onNewVehicleListReceived
            self._arena.onVehicleAdded += self._onVehicleAdded
            self._arena.onVehicleUpdated += self._onVehicleUpdated

    def _onAvatarBecomeNonPlayer(self, *args):
        # The player left the battle or the replay.
        self._stopFollowing()

    def _onNewVehicleListReceived(self):
        # The client got the whole list of the players.
        self._log.write('onNewVehicleListReceived', {})
        self._readArenaPlayers()

    def _onVehicleAdded(self, vehicleID):
        # A player was added to the list.
        self._log.write('onVehicleAdded', {'vehicleID': vehicleID})
        self._readArenaPlayers()

    def _onVehicleUpdated(self, vehicleID):
        # A player's data in the list changed.
        self._log.write('onVehicleUpdated', {'vehicleID': vehicleID})
        self._readArenaPlayers()

    def _readArenaPlayers(self):
        # Each player of the arena's list and its vehicle to the battle the player is in, as the client knows them now.
        current = currentBattle(self._store)
        if current is None:
            return
        readArenaPlayers(current, self._arena)

    def _stopFollowing(self):
        if self._arena is not None:
            self._arena.onVehicleUpdated -= self._onVehicleUpdated
            self._arena.onVehicleAdded -= self._onVehicleAdded
            self._arena.onNewVehicleListReceived -= self._onNewVehicleListReceived
            self._arena = None
