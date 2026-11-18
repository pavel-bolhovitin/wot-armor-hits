# -*- coding: utf-8 -*-
"""The vehicle catalog of a battle: each vehicle of each player the battle met, once (Battle.vehicleCatalog).

A player of a battle is its battlePlayerId, the client's arena vehicleID: the only key of a player that is unique in
a battle, and the same through the player's deaths, respawns and vehicle changes (.claude/rules/battle-modes.md). A
vehicle of a player is one CatalogVehicle: the player's id and the vehicle's compact descriptor. The descriptor is
always taken from the same place, the arena's list, and from the vehicle entity only when the list has none
(playerVehicle): so a vehicle has one descriptor, and the player's own one has its optional devices, which only the
arena's list has.

In the fog of war the client does not know an enemy's vehicle until it is spotted, so the vehicle can be met without
a descriptor: it is the player's vehicle met last, or a new one when the player was not met yet. Once the client tells
the descriptor, the player's vehicle without one gets it, instead of a new one; the hits that refer to it with it.

A vehicle also has its player's data, the same on all the player's vehicles: the name, the clan tag, the team and the
platoon. The platoon is the client's number of it in the team, as its players panel shows it (the arena data
provider's squadIndex, by its squad finder: none in a mode without platoons, also in a training room, where all the
players of a team have one prebattleID). The data can change in the battle: a platoon made by an invitation accepted
in the battle, a name or a clan tag the client did not know yet. So whenever the player's data are met again (a hit,
a snapshot, the arena telling a player changed: battles.py), all the player's vehicles in the catalog get them
(withPlayersNow), and never one more vehicle for them. A value the client does not know (None) or an empty one (a name
or a clan tag it may hide, no platoon) never takes the place of one met before.

The battle, its hits and their snapshots refer to the vehicles by their index in the catalog
(Battle.playerVehicleIndex, Hit.shooterVehicleIndex and targetVehicleIndex, SnapshotVehicle.vehicleIndex;
Battle.vehicle gives the vehicle of an index). A vehicle goes to the catalog before what refers to it: the player's
vehicle when the battle starts and when it changes (battles.py), the two vehicles of a hit and then those of its
snapshot before the hit is made (hit_collector.py).
"""
import BigWorld
from helpers import dependency
from skeletons.gui.battle_session import IBattleSessionProvider

from gui.mods.sagtary_armor_hits.data.hits import compactDescriptor, vehicleTypeId
from gui.mods.sagtary_armor_hits.data.record import Record


class CatalogVehicle(Record):
    FIELDS = (
        ('battlePlayerId', 0),  # the player in the battle: the client's arena vehicleID; 0 when not known; below 0
                                # in a battle read from an older file, which did not keep it
        ('playerName', ''),     # the player's name; '' when not known
        ('clanTag', None),      # the tag of the player's clan, as the client shows it in brackets after the name; ''
                                # for none, None when not known
        ('team', None),         # the player's team (the arena's), None when not known
        ('platoon', None),      # the player's platoon: its number in the team as the client shows it, 1, 2, ...; 0
                                # for none, None when not known. A platoon made in the battle is the player's one
        ('vehicleDescriptor', ''),
                                # the vehicle's compact descriptor (type, modules; the player's own one also its
                                # optional devices), hex; '' when not known yet
    )
    KINDS = {'clanTag': ''}
    __slots__ = tuple(name for name, _ in FIELDS)

    @property
    def vehicleId(self):
        # The vehicle's type (intCD), from its compact descriptor; 0 when not known.
        return vehicleTypeId(self.vehicleDescriptor)


# The fields of a vehicle that are its player's, the same on all the player's vehicles.
_PLAYER_FIELDS = ('playerName', 'clanTag', 'team', 'platoon')


def _platoon(vehicleID):
    # The number of the player's platoon in the team as the client shows it, 0 for none; None when not known.
    arenaDP = dependency.instance(IBattleSessionProvider).getArenaDP()
    return arenaDP.getVehicleInfo(vehicleID).squadIndex if arenaDP is not None else None


def _player(arena, vehicleID):
    # {player field: value} of a player (the client's arena vehicleID) as the client knows the player now: from the
    # arena's list, nothing known when it has not the player.
    arenaVehicle = (arena.vehicles.get(vehicleID) or {}) if arena is not None else {}
    if not arenaVehicle:
        return {'playerName': '', 'clanTag': None, 'team': None, 'platoon': None}
    return {'playerName': arenaVehicle.get('name') or '', 'clanTag': arenaVehicle.get('clanAbbrev') or '',
            'team': arenaVehicle.get('team'), 'platoon': _platoon(vehicleID)}


def playerVehicle(arena, vehicleID):
    # The vehicle of a player (the client's arena vehicleID) as it is now, with its player's data: its descriptor from
    # the arena's list (the player's own one with its optional devices), from the vehicle the client sees only when the
    # list has none (the fog of war).
    arenaVehicle = (arena.vehicles.get(vehicleID) or {}) if arena is not None else {}
    descriptor = arenaVehicle.get('vehicleType') or getattr(BigWorld.entities.get(vehicleID), 'typeDescriptor', None)
    return CatalogVehicle(battlePlayerId=vehicleID, vehicleDescriptor=compactDescriptor(descriptor),
                          **_player(arena, vehicleID))


def _merged(value, known):
    # A player's field as met now over the one met before: a value not known or empty never takes the place of one.
    return known if value is None or (not value and known) else value


def _withPlayers(catalog, players):
    # The catalog with the data of the players ({battlePlayerId: {player field: value}}) on all their vehicles there.
    vehicles = []
    for vehicle in catalog:
        player = players.get(vehicle.battlePlayerId) or {}
        values = dict((name, _merged(value, getattr(vehicle, name))) for name, value in player.items())
        if any(value != getattr(vehicle, name) for name, value in values.items()):
            vehicle = vehicle.replace(**values)
        vehicles.append(vehicle)
    return tuple(vehicles)


def withPlayersNow(catalog, arena):
    # The catalog with each of its players as the client knows them now, on all their vehicles.
    playerIds = set(vehicle.battlePlayerId for vehicle in catalog if vehicle.battlePlayerId > 0)
    return _withPlayers(catalog, dict((playerId, _player(arena, playerId)) for playerId in playerIds))


def withVehicle(catalog, vehicle):
    # (catalog, index): the catalog (a tuple of CatalogVehicle) with the vehicle as met now, and its index there; the
    # player's vehicles there get the player's data the vehicle has.
    catalog = _withPlayers(catalog, {
        vehicle.battlePlayerId: dict((name, getattr(vehicle, name)) for name in _PLAYER_FIELDS)})
    playerIndexes = [index for index, known in enumerate(catalog) if known.battlePlayerId == vehicle.battlePlayerId]
    if playerIndexes:
        # A new vehicle of a player met before has the player's data as they are now on the others.
        last = catalog[playerIndexes[-1]]
        vehicle = vehicle.replace(**dict((name, getattr(last, name)) for name in _PLAYER_FIELDS))
    if not vehicle.vehicleDescriptor:
        # The vehicle is not known now: the player's vehicle met last.
        if playerIndexes:
            return catalog, playerIndexes[-1]
        return catalog + (vehicle,), len(catalog)
    for index in playerIndexes:
        if catalog[index].vehicleDescriptor == vehicle.vehicleDescriptor:
            return catalog, index
    for index in playerIndexes:
        if not catalog[index].vehicleDescriptor:
            # The player's vehicle met before it was known.
            known = catalog[index].replace(vehicleDescriptor=vehicle.vehicleDescriptor)
            return catalog[:index] + (known,) + catalog[index + 1:], index
    return catalog + (vehicle,), len(catalog)
