"""The client's calls and data as the mod's events (models/events.py).

Each function takes the arena_unique_id and the server_time of the event, then the arguments of the
client's call under the client's names. A changed signature of the client is a TypeError.
"""
from __future__ import absolute_import, division, print_function

import time

import BattleReplay
import BigWorld
import constants
import helpers
import Math
from gun_rotation_shared import decodeGunAngles
from helpers import dependency
from skeletons.gui.battle_session import IBattleSessionProvider
from VehicleEffects import DamageFromShotDecoder

from ..models import events
from .serialize import to_json, to_rounded, to_time

# Decimal places of the numbers in the battle file: below them the client's float32 or the
# server's packing carries nothing (v2-refactor-plan.md).
_METERS = 4  # positions, the center of an explosion, the ends of a hit point
_RADIANS = 5  # the rotation of a vehicle and of the camera, hit_dir_yaw
_GUN_RADIANS = 4  # the turret and the gun: 10 and 6 bits of gunAnglesPacked
_CALIBER = 1  # millimeters, packed in tenths
_VELOCITY = 2  # meters per second

_PERIODS = {
    constants.ARENA_PERIOD.IDLE: 'idle',
    constants.ARENA_PERIOD.WAITING: 'waiting',
    constants.ARENA_PERIOD.PREBATTLE: 'prebattle',
    constants.ARENA_PERIOD.BATTLE: 'battle',
    constants.ARENA_PERIOD.AFTERBATTLE: 'after_battle',
}


def client_version():
    """Return the client's version as its version.xml has it: "v.2.4.2.1 #1011"."""
    return to_json(helpers.getClientVersion())


def _fields(source, names):
    # {the mod's name: value} of a FIXED_DICT of the client; names are pairs (the mod's name, the
    # client's name).
    return {name: to_json(getattr(source, client_name)) for name, client_name in names}


# Players and vehicles.

def _vehicle_seen(vehicle_id, info):
    # The arena's list first, the entity only when the list has no vehicle: .claude/rules/battle-
    # modes.md.
    descriptor, max_health = info.get('vehicleType'), info.get('maxHealth')
    if descriptor is None:
        entity = BigWorld.entities.get(vehicle_id)
        descriptor = getattr(entity, 'typeDescriptor', None)
        if descriptor is None:
            return None
        max_health = entity.publicInfo.maxHealth
    return {
        'vehicle_descriptor': descriptor.makeCompactDescr().encode('hex'),
        'max_health': max_health,
    }


def _player_seen(arena, vehicle_id):
    info = arena.vehicles.get(vehicle_id)
    if info is None:
        info, platoon = {}, None
    else:
        arena_dp = dependency.instance(IBattleSessionProvider).getArenaDP()
        platoon = arena_dp.getVehicleInfo(vehicle_id).squadIndex
    return {
        'battle_player_id': vehicle_id,
        'name': to_json(info.get('name')),
        'clan_abbrev': to_json(info.get('clanAbbrev')),
        'team': info.get('team'),
        'platoon': platoon,
        'vehicle': _vehicle_seen(vehicle_id, info),
    }


def _players_seen(vehicle_ids):
    arena = BigWorld.player().arena
    return [_player_seen(arena, vehicle_id) for vehicle_id in sorted(vehicle_ids)]


def _hit_players_seen(target_id, attacker_id):
    # attacker_id 0 is no attacker; a player can hit the own vehicle.
    return _players_seen({target_id, attacker_id} - {0})


# The snapshot.

def _axes(name, vector):
    # A vector as a field for each axis: position_x, position_y, position_z; None for each.
    vector = vector or [None] * 3
    return {'%s_%s' % (name, axis): value for axis, value in zip('xyz', vector)}


def _shell_params_switcher(vehicle):
    component = vehicle.dynamicComponents.get('shellParamsSwitcherController')
    if component is None:
        return None
    status, public_status = component.status, component.publicStatus
    return {
        'status': None if status is None else {
            'state': status.state,
            'end_time': to_time(status.endTime)},
        'public_status': None if public_status is None else {
            'is_active': public_status.isActive,
            'last_active_shot_timestamp': to_time(public_status.lastActiveShotTimestamp)},
    }


def _visible_state(vehicle):
    pitch_limits = vehicle.typeDescriptor.gun.pitchLimits['absolute']
    turret_yaw, gun_pitch = decodeGunAngles(vehicle.gunAnglesPacked, pitch_limits)
    state = {
        'is_visible': 1,
        'health': vehicle.health,
        'turret_rotation_y': to_rounded(turret_yaw, _GUN_RADIANS),
        'gun_rotation_x': to_rounded(gun_pitch, _GUN_RADIANS),
        'shell_params_switcher': _shell_params_switcher(vehicle),
    }
    state.update(_axes('position', to_rounded(vehicle.position, _METERS)))
    # Angles around the axes x, y, z.
    state.update(_axes('rotation', to_rounded(
        [vehicle.pitch, vehicle.yaw, vehicle.roll], _RADIANS)))
    return state


def _last_health(vehicle_id):
    # The health the client saw last, as its players panel shows it; the full one of a vehicle it
    # has not seen yet. None of a destroyed one, and of all in a mode without the controller.
    controller = dependency.instance(IBattleSessionProvider).dynamic.battleField
    health_info = None if controller is None else controller.getVehicleHealthInfo(vehicle_id)
    return None if health_info is None else health_info[0]


def _minimap_state(vehicle_id, position):
    state = {
        'is_visible': 0,
        'health': _last_health(vehicle_id),
        'turret_rotation_y': None,
        'gun_rotation_x': None,
        'shell_params_switcher': None,
    }
    state.update(_axes('position', to_rounded(position, _METERS)))
    state.update(_axes('rotation', None))
    return state


def _snapshot_vehicles(arena):
    # A vehicle the client does not know the place of is not in the snapshot.
    vehicles = []
    for vehicle_id in sorted(arena.vehicles):
        vehicle = BigWorld.entities.get(vehicle_id)
        if vehicle is not None and vehicle.isStarted:
            state = _visible_state(vehicle)
        elif vehicle_id in arena.positions:
            state = _minimap_state(vehicle_id, arena.positions[vehicle_id])
        else:
            continue
        is_alive = to_json(arena.vehicles[vehicle_id]['isAlive'])
        vehicles.append(dict(state, battle_player_id=vehicle_id, is_alive=is_alive))
    return vehicles


def _snapshot_seen():
    # The camera's roll is not kept: the direction of the view is pitch and yaw.
    camera = Math.Matrix(BigWorld.camera().invViewMatrix)
    return {
        'camera_rotation_x': to_rounded(camera.pitch, _RADIANS),
        'camera_rotation_y': to_rounded(camera.yaw, _RADIANS),
        'vehicles': _snapshot_vehicles(BigWorld.player().arena),
    }


# Hit points.

def _hit_point(point, collisions):
    decoded = DamageFromShotDecoder.parseHitPoint(point, collisions)
    if decoded is None:
        return None
    part_index, hit_effect_code, start, end, hit_type, shell_type, caliber = decoded
    parent_part_index = None
    if part_index > collisions.maxStaticPartIndex:
        parent_part_index = collisions.getParentPartIndex(part_index)
    point = {
        'part_index': part_index,
        'parent_part_index': parent_part_index,
        'hit_effect_code': hit_effect_code,
        'hit_type': hit_type,
        'shell_type': shell_type,
        'caliber': to_rounded(caliber, _CALIBER),
    }
    point.update(_axes('start', to_rounded(start, _METERS)))
    point.update(_axes('end', to_rounded(end, _METERS)))
    return point


def _hit_points(vehicle, points):
    # A point the client cannot decode is None: all of them without the vehicle's collisions.
    collisions = vehicle.appearance.collisions if vehicle.isStarted else None
    return [None if collisions is None else _hit_point(point, collisions) for point in points]


# Events.

def avatar_ready(arena_unique_id, server_time):
    """g_playerEvents.onAvatarReady."""
    player = BigWorld.player()
    return events.AvatarReady.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'client_version': client_version(),
        'client_realm': constants.CURRENT_REALM,
        'arena_type_id': player.arenaTypeID,
        'arena_gui_type': player.arenaGuiType,
        'is_replay': bool(BattleReplay.isPlaying()),
        'recorder_id': player.playerVehicleID,
        'players': _players_seen(set(player.arena.vehicles) | {player.playerVehicleID}),
        'wall_time': to_time(time.time()),
    })


def arena_period_changed(arena_unique_id, server_time, period, periodEndTime, periodLength,
                         periodAdditionalInfo):
    """arena.onPeriodChange."""
    return events.ArenaPeriodChanged(
        arena_unique_id=arena_unique_id,
        server_time=server_time,
        period=_PERIODS[period],
        period_end_time=to_time(periodEndTime),
        period_length=to_time(periodLength),
        wall_time=to_time(time.time()))


def _players_changed(arena_unique_id, server_time, reason, vehicle_id):
    # All players: when a platoon is made, the arena tells only one of its players and the others
    # change too.
    return events.PlayersChanged.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'reason': reason,
        'battle_player_id': vehicle_id,
        'players': _players_seen(BigWorld.player().arena.vehicles),
    })


def player_list_received(arena_unique_id, server_time):
    """arena.onNewVehicleListReceived."""
    return _players_changed(arena_unique_id, server_time, events.LIST_RECEIVED, None)


def player_added(arena_unique_id, server_time, vehicleID):
    """arena.onVehicleAdded."""
    return _players_changed(arena_unique_id, server_time, events.ADDED, vehicleID)


def player_updated(arena_unique_id, server_time, vehicleID):
    """arena.onVehicleUpdated."""
    return _players_changed(arena_unique_id, server_time, events.UPDATED, vehicleID)


def _was_destroyed(vehicle, damage):
    # Whether the vehicle was destroyed before the hit. Not by the health: a vehicle that drowned
    # or lost its crew has some left. Not by isAlive() alone: it is already False at the shell that
    # kills the crew, but that one does damage.
    return not vehicle.isAlive() and not damage


def _is_kept(vehicle, attacker_id, damage):
    # A hit the battle keeps: the recorder shot or was hit, and the vehicle was not destroyed
    # before it. The client gets the hits between other players too, for every vehicle it knows.
    recorder_id = BigWorld.player().playerVehicleID
    return recorder_id in (vehicle.id, attacker_id) and not _was_destroyed(vehicle, damage)


def shot_damage_shown(arena_unique_id, server_time, vehicle, attackerID, hitPoints, effectsIndex,
                      prefabEffIndex, damage, damageFactor, lastMaterialIsShield, shellVelocity,
                      gunInstallationIndex):
    """Vehicle.showDamageFromShot; None for a hit the battle does not keep (_is_kept)."""
    if not _is_kept(vehicle, attackerID, damage):
        return None
    return events.ShotDamageShown.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'target_battle_player_id': vehicle.id,
        'attacker_battle_player_id': attackerID,
        'hit_points': _hit_points(vehicle, hitPoints),
        'effects_index': effectsIndex,
        'prefab_eff_index': prefabEffIndex,
        'damage': damage,
        'damage_factor': damageFactor,
        'last_material_is_shield': lastMaterialIsShield,
        'shell_velocity': to_rounded(shellVelocity, _VELOCITY),
        'gun_installation_index': gunInstallationIndex,
        'players': _hit_players_seen(vehicle.id, attackerID),
        'snapshot': _snapshot_seen(),
    })


def explosion_damage_shown(arena_unique_id, server_time, vehicle, attackerID, center, effectsIndex,
                           damage, damageFactor, gunInstallationIndex):
    """Vehicle.showDamageFromExplosion; None for a hit the battle does not keep (_is_kept)."""
    if not _is_kept(vehicle, attackerID, damage):
        return None
    fields = {
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'target_battle_player_id': vehicle.id,
        'attacker_battle_player_id': attackerID,
        'effects_index': effectsIndex,
        'damage': damage,
        'damage_factor': damageFactor,
        'gun_installation_index': gunInstallationIndex,
        'players': _hit_players_seen(vehicle.id, attackerID),
        'snapshot': _snapshot_seen(),
    }
    fields.update(_axes('center', to_rounded(center, _METERS)))
    return events.ExplosionDamageShown.from_dict(fields)


def battle_events_received(arena_unique_id, server_time, component, battleEvents):
    """OwnVehicle.onBattleEvents."""
    return events.BattleEventsReceived.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'battle_player_id': component.entity.id,
        'events': [_fields(battle_event, (
            ('event_type', 'eventType'),
            ('target_battle_player_id', 'targetID'),
            ('details', 'details'),
            ('count', 'count'))) for battle_event in battleEvents],
    })


def hit_direction_shown(arena_unique_id, server_time, component, data):
    """OwnVehicle.showOwnVehicleHitDirection."""
    fields = _fields(data, (
        ('hit_dir_yaw', 'hitDirYaw'),
        ('attacker_battle_player_id', 'attackerID'),
        ('damage', 'damage'),
        ('crits', 'crits'),
        ('is_blocked', 'isBlocked'),
        ('is_shell_he', 'isShellHE'),
        ('target_battle_player_id', 'damagedID'),
        ('attack_reason_id', 'attackReasonID')))
    fields['hit_dir_yaw'] = to_rounded(fields['hit_dir_yaw'], _RADIANS)
    return events.HitDirectionShown(
        arena_unique_id=arena_unique_id, server_time=server_time, **fields)


def ammo_changed(arena_unique_id, server_time, component, ammoList):
    """OwnVehicle.update_vehicleAmmoList."""
    return events.AmmoChanged.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'battle_player_id': component.entity.id,
        'ammo': [dict(_fields(ammo, (
            ('compact_descr', 'compactDescr'),
            ('quantity', 'quantity'),
            ('quantity_in_clip', 'quantityInClip'),
            ('previous_stage', 'previousStage'),
            ('total_time', 'totalTime'),
            ('index', 'index'))), end_time=to_time(ammo.endTime)) for ammo in ammoList],
    })


def damage_info_changed(arena_unique_id, server_time, component, damageInfoList):
    """OwnVehicle.update_vehicleDamageInfoList."""
    return events.DamageInfoChanged.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'battle_player_id': component.entity.id,
        'damage_infos': [_fields(damage_info, (
            ('extra_index', 'extraIndex'),
            ('damage_index', 'damageIndex'),
            ('attacker_battle_player_id', 'entityID'),
            ('equipment_id', 'equipmentID'),
            ('damage_ext_index', 'damageExtIndex'))) for damage_info in damageInfoList],
    })


def shot_results_shown(arena_unique_id, server_time, avatar, results):
    """PlayerAvatar.showShotResults, without the results on vehicles already destroyed."""
    # A call has a result for each vehicle and shell: a splash, a salvo, a burst.
    was_destroyed = constants.VEHICLE_HIT_FLAGS.VEHICLE_WAS_DEAD_BEFORE_ATTACK
    return events.ShotResultsShown.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'results': [_fields(result, (
            ('target_battle_player_id', 'vehicleID'),
            ('hit_flags', 'hitFlags'),
            ('gun_installation_index', 'gunInstallationIndex')))
            for result in results if not result.hitFlags & was_destroyed],
    })


def vehicle_destroyed(arena_unique_id, server_time, vehicle, newHealth, oldHealth, attackerID,
                      attackReasonID, attackReasonExtID):
    """Vehicle.onHealthChanged; None but for a vehicle the recorder destroyed."""
    if newHealth > 0 or attackerID != BigWorld.player().playerVehicleID:
        return None
    return events.VehicleDestroyed.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'battle_player_id': vehicle.id,
        'health': newHealth,
        'attacker_battle_player_id': attackerID,
        'attack_reason_id': attackReasonID,
    })


def other_vehicle_damaged_devices_shown(arena_unique_id, server_time, avatar, vehicleID,
                                        damagedExtras, destroyedExtras):
    """PlayerAvatar.showOtherVehicleDamagedDevices."""
    return events.OtherVehicleDamagedDevicesShown.from_dict({
        'arena_unique_id': arena_unique_id,
        'server_time': server_time,
        'target_battle_player_id': vehicleID,
        'damaged_extras': to_json(damagedExtras),
        'destroyed_extras': to_json(destroyedExtras),
    })


def round_finished(arena_unique_id, server_time, winnerTeam, reason):
    """g_playerEvents.onRoundFinished."""
    return events.RoundFinished(
        arena_unique_id=arena_unique_id, server_time=server_time, winner_team=winnerTeam,
        reason=reason)


def avatar_left(arena_unique_id):
    """g_playerEvents.onAvatarBecomeNonPlayer: the client has no time of the server any more."""
    return events.AvatarLeft(arena_unique_id=arena_unique_id, server_time=None)


def battle_results_received(results):
    """serviceChannel.onChatMessageReceived, battle results: in the hangar too, without a time."""
    return events.BattleResultsReceived(
        arena_unique_id=results.get('arenaUniqueID'), server_time=None,
        is_winner=results.get('isWinner'))
