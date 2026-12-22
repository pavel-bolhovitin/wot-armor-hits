"""What the 3D scene shows of a hit (HitRow.scene): the shell's way through the target's parts,
the target's turret and gun as they were at the hit, where a shell burst near the target.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.hits import SHOT
from ..models.record import Record
from .codes import HIGH_EXPLOSIVE


class ScenePoint(Record, namedtuple('ScenePoint', (
        'part_index', 'start', 'end', 'hit_effect_code'))):
    """A point of the shell's way: its part of the target (the client's collision part, as the
    battle keeps it), the start and the end of the shell's way through the armor there, (x, y, z)
    in meters in the part's space, and what the shell did (VEHICLE_HIT_EFFECT)."""

    __slots__ = ()


class Burst(Record, namedtuple('Burst', ('center', 'target_position', 'target_rotation'))):
    """Where a shell burst near the target and where the target was then, in the world: center
    and target_position (x, y, z) in meters, target_rotation (x, y, z) in radians."""

    __slots__ = ()


class HitScene(Record, namedtuple('HitScene', (
        'points', 'caliber', 'turret_yaw', 'gun_pitch', 'burst'))):
    """A hit in the 3D scene.

    points: the shell's points the client decoded (ScenePoint), in their order; none for a
    burst. caliber: the shell's, in millimeters, None when not known; a burst's is the one of
    the high explosive shells of the attacker's gun. turret_yaw, gun_pitch: the
    target's turret and gun in radians, None when the client did not see the target. burst:
    Burst of a shell that burst near the target, None for a shell's points and when the client
    did not see the target.
    """

    __slots__ = ()


def hit_scene(battle, hit, gun_shells):
    """Return the HitScene of the battle's hit (models.hits.ShotHit or ExplosionHit).

    gun_shells: the shells of the attacker's gun (services.interfaces.Shell), none when its
    vehicle is not known.
    """
    target = _target(battle, hit)
    turret_yaw = None if target is None else target.turret_rotation_y
    gun_pitch = None if target is None else target.gun_rotation_x
    if hit.kind == SHOT:
        points = [point for point in hit.hit_points if point is not None]
        calibers = [point.caliber for point in points if point.caliber]
        return HitScene(
            points=tuple(ScenePoint(
                part_index=point.part_index,
                start=(point.start_x, point.start_y, point.start_z),
                end=(point.end_x, point.end_y, point.end_z),
                hit_effect_code=point.hit_effect_code) for point in points),
            caliber=calibers[0] if calibers else None,
            turret_yaw=turret_yaw, gun_pitch=gun_pitch, burst=None)
    burst = None
    if target is not None and target.rotation_y is not None:
        burst = Burst(
            center=(hit.center_x, hit.center_y, hit.center_z),
            target_position=(target.position_x, target.position_y, target.position_z),
            target_rotation=(target.rotation_x, target.rotation_y, target.rotation_z))
    calibers = [shell.caliber for shell in gun_shells if shell.kind == HIGH_EXPLOSIVE]
    return HitScene(points=(), caliber=calibers[0] if calibers else None,
                    turret_yaw=turret_yaw, gun_pitch=gun_pitch, burst=burst)


def _target(battle, hit):
    # The target in the snapshot of the hit, when the client saw it; None otherwise.
    snapshot = battle.snapshots.at(hit.server_time)
    if snapshot is None:
        return None
    for vehicle in snapshot.vehicles:
        if vehicle.battle_player_id == hit.target_battle_player_id and vehicle.is_visible:
            return vehicle
    return None
