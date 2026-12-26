"""The way of a hit's shell on the hangar's vehicle and how it looks in the scene.

The way (hit_way) from the hit's points (queries.hit_scene.HitScene) on the vehicle's parts as
they are now (part_matrix): the chassis, the hull, the turret and the gun by the nodes the
client puts its hit effects of a part on, the second pair of tracks by the chassis' node, a
wheel by its place in the collision model, which the client loads some frames after the vehicle
(until then its point has no place), and the chassis' axes: a wheel's points are along them in
the battle, but the hangar's collision model has the wheels turned another way. A point is the
middle of the shell's way through the part's armor, the shell's direction is along that way:

- the lead: _LEAD meters before the first point, along the direction there;
- the links: on to the next point after a ricochet or a spaced armor's pierce
  (ARMOR_PIERCED_NO_DAMAGE), where the shell goes on;
- the way out: after a last ricochet, _RICOCHET meters mirrored by the armor's normal there
  (the client's collision model): the server does not tell where the shell went;
- after a pierce, nothing;
- a high explosive shell bursts at its first point: its other points are what the burst hit,
  so only the lead;
- a burst near the vehicle: where it burst, put on the chassis as it was on the target's, then
  on the hangar's ground under or over that place, as the battle's ground is not the hangar's.
  The server does not tell where the shell came from.

The look (put_way): white, the lead solid, the links and the way out dashed. At the lead's start
the shell's model (shell_model.py), its tip _GAP meters before it; in the shooter view the
sight instead. A burst is a ball _BURST_RISE meters over the ground, a ring and rays round it and
the shell's model upright close over it, its tip down, also where the vehicle is in its place; no
line up from it, which would look like a shell falling from above. In the shooter view too:
without the shell's way there is nothing to look along.
"""
from __future__ import absolute_import, division, print_function

import math

import BigWorld
import Math

from ...queries.codes import RICOCHETS
from .shapes import unit
from .shell_model import has_model, put_shell, put_sight

# The nodes of the parts by the part's index (TankPartIndexes: chassis, hull, turret, gun);
# the gun's is its inclination's (TankPartNames.getActualNodeNameByPartName).
_PART_NODES = ('chassis', 'hull', 'turret', 'Gun')
# VEHICLE_HIT_EFFECT: the points after which the shell goes on, a ricochet or
# ARMOR_PIERCED_NO_DAMAGE.
_GOES_ON = RICOCHETS + (0,)
_HIGH_EXPLOSIVE = 'HIGH_EXPLOSIVE'
# Meters: the lead before the first point, the way out after a ricochet.
_LEAD = 2.5
_RICOCHET = 1.5
# Meters: the way's radius, a gap between the shell's tip and the way.
_RADIUS = 0.009
_GAP = 0.08
# Meters: a burst's ball's diameter, its middle over the ground, the shell's tip over the middle,
# the ring's radius.
_BURST = 0.15
_BURST_RISE = 0.12
_BURST_SHELL = 0.15
_BURST_RING = 0.42
# A burst's rays, in turn low and steep: (the rise for 1 meter aside, the end from the middle in
# meters); their number and their start from the middle in meters.
_BURST_RAYS = ((0.15, 0.8), (0.75, 0.62))
_BURST_RAY_COUNT = 12
_BURST_RAY_START = 0.17
# Meters over and under the chassis the hangar's ground is looked for.
_GROUND_OVER = 2.0
_GROUND_UNDER = 5.0
# wg_collideSegment: skip what the client's own search of the static scene skips
# (AimingSystems.__collideStaticOnly).
_SKIP_FLAGS = 128
_WHITE = 0xFFFFFFFF


class Way(object):
    """A hit's way in the scene, in the world.

    lead: (start, first point) or None. links, out: [(start, end)] of dashed pieces. first: the
    first point and the shell's direction there (a unit vector), or for a burst the point where
    it burst and the direction to the vehicle; None without them. burst: the middle of the
    burst's ball or None.
    """

    __slots__ = ('lead', 'links', 'out', 'first', 'burst')

    def __init__(self):
        self.lead = None
        self.links = []
        self.out = []
        self.first = None
        self.burst = None


def part_matrix(entity, part_index):
    """Return the world matrix of the part (its space) of the hangar's vehicle entity; None for a
    wheel the collision model does not have (yet) and for a part the vehicle does not have."""
    node = entity.appearance.compoundModel.node
    if part_index < 0:
        collisions = entity.appearance.collisions
        if collisions is None or not collisions.hasAttachment(part_index):
            return None
        wheel = Math.Matrix(node(_PART_NODES[0]))
        wheel.translation = Math.Matrix(collisions.getPartTransform(part_index)).translation
        return wheel
    # The pairs of tracks after the first one (the chassis) are the parts after the gun
    # (model_assembler.trackPairIdxToCollisionIdx).
    more_tracks = max(0, len(entity.typeDescriptor.chassis.trackPairs or ()) - 1)
    if part_index >= len(_PART_NODES) + more_tracks:
        return None
    return Math.Matrix(node(_PART_NODES[part_index if part_index < len(_PART_NODES) else 0]))


def has_way(scene, kind):
    """Whether the hit (queries.hit_scene.HitScene) of the shell kind has a way to draw: a
    point or a burst."""
    return scene.burst is not None or bool(_way_points(scene, kind))


def is_ricochet_out(scene, kind):
    """Whether the hit's way ends in a ricochet: it needs the armor's normal at its last
    point."""
    points = _way_points(scene, kind)
    return bool(points) and points[-1].hit_effect_code in RICOCHETS


def armor_normal(collisions, scene, kind):
    """Return the armor's normal at the last point of the hit's way in its part's space, from the
    vehicle's collision model; None while the model does not have the point and for a wheel, which
    the model has turned another way."""
    point = _way_points(scene, kind)[-1]
    if (point.part_index < 0 or collisions is None
            or not collisions.hasAttachment(point.part_index)):
        return None
    start, end = Math.Vector3(*point.start), Math.Vector3(*point.end)
    distance, _, normal, _ = collisions.collideLocal(point.part_index, start, end)
    normal = Math.Vector3(normal)
    if distance < 0.0 or distance > (end - start).length + 0.01:
        return None
    if not 0.5 < normal.length < 1.5:
        return None
    return unit(normal)


def burst_on_vehicle(burst):
    """Return where the shell burst (queries.hit_scene.Burst) in the target's space."""
    matrix = Math.Matrix()
    position, rotation = burst.target_position, burst.target_rotation
    matrix.setRotateYPR(Math.Vector3(rotation[1], rotation[0], rotation[2]))
    matrix.translation = Math.Vector3(*position)
    matrix.invert()
    return matrix.applyPoint(Math.Vector3(*burst.center))


def hit_way(scene, kind, entity, normal, burst_point, space_id):
    """Return the Way of the hit (queries.hit_scene.HitScene) of the shell kind (a name of
    SHELL_TYPES_LIST, None when not known) on the hangar's vehicle entity as it is now; normal: the
    armor's normal at a last ricochet (armor_normal) or None; burst_point: burst_on_vehicle of
    its burst, None without one; space_id: the hangar's space."""
    way = Way()
    if burst_point is not None:
        _put_burst(way, entity, burst_point, space_id)
        return way
    points = []
    for point in _way_points(scene, kind):
        start, end = Math.Vector3(*point.start), Math.Vector3(*point.end)
        matrix = part_matrix(entity, point.part_index)
        if matrix is None or (end - start).length < 1e-6:
            continue
        points.append((point, matrix, matrix.applyPoint((start + end) * 0.5),
                       unit(matrix.applyVector(end - start))))
    if not points:
        return way
    _, _, first, direction = points[0]
    way.lead = (first - direction * _LEAD, first)
    way.first = (first, direction)
    for previous, current in zip(points, points[1:]):
        if previous[0].hit_effect_code not in _GOES_ON:
            return way
        way.links.append((previous[2], current[2]))
    point, matrix, position, direction = points[-1]
    if point.hit_effect_code in RICOCHETS and normal is not None:
        normal = unit(matrix.applyVector(normal))
        mirrored = unit(direction - normal * (2.0 * direction.dot(normal)))
        way.out.append((position, position + mirrored * _RICOCHET))
    return way


def put_way(shapes, way, kind, caliber, is_shooter_view):
    """Put the way into the shapes (shapes.SceneShapes): at its start the model of the shell
    kind of the caliber (millimeters, None when not known), or the sight in the shooter view."""
    if way.lead is not None:
        start, first = way.lead
        direction = way.first[1]
        shapes.tube(start, first, _RADIUS, _WHITE)
        if is_shooter_view:
            put_sight(shapes, start, direction)
        elif has_model(kind):
            put_shell(shapes, start - direction * _GAP, direction, caliber, kind)
    for start, end in way.links + way.out:
        shapes.dashed(start, end, _RADIUS, _WHITE)
    if way.burst is not None:
        _draw_burst(shapes, way.burst, caliber)


def _draw_burst(shapes, middle, caliber):
    up = Math.Vector3(0.0, 1.0, 0.0)
    shapes.sphere(middle, _BURST, _WHITE)
    shapes.ring(middle, up, _BURST_RING, _RADIUS, _WHITE)
    for index in range(_BURST_RAY_COUNT):
        rise, end = _BURST_RAYS[index % len(_BURST_RAYS)]
        angle = 2.0 * math.pi * index / _BURST_RAY_COUNT
        ray = unit(Math.Vector3(math.cos(angle), rise, math.sin(angle)))
        shapes.tube(middle + ray * _BURST_RAY_START, middle + ray * end, _RADIUS, _WHITE)
    put_shell(shapes, middle + up * _BURST_SHELL, up * -1.0, caliber, _HIGH_EXPLOSIVE)


def _way_points(scene, kind):
    # The points of the way: a high explosive shell bursts at its first one.
    return scene.points[:1] if kind == _HIGH_EXPLOSIVE else scene.points


def _ground_height(space_id, point, chassis_height):
    # The height of the hangar's ground at the point; the chassis' where there is none.
    met = BigWorld.wg_collideSegment(
        space_id, Math.Vector3(point.x, chassis_height + _GROUND_OVER, point.z),
        Math.Vector3(point.x, chassis_height - _GROUND_UNDER, point.z), _SKIP_FLAGS)
    return chassis_height if met is None else met.closestPoint.y


def _put_burst(way, entity, burst_point, space_id):
    chassis = part_matrix(entity, 0)
    place, vehicle = chassis.applyPoint(burst_point), chassis.translation
    height = _ground_height(space_id, place, vehicle.y) + _BURST_RISE
    centre = Math.Vector3(place.x, height, place.z)
    # Level: under the vehicle it would be up, and the camera would look along it.
    to_vehicle = Math.Vector3(vehicle.x - place.x, 0.0, vehicle.z - place.z)
    if to_vehicle.length < 1e-3:
        to_vehicle = chassis.applyVector(Math.Vector3(0.0, 0.0, 1.0))
    way.burst = centre
    way.first = (centre, unit(to_vehicle))
