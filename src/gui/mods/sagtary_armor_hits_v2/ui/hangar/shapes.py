"""SceneShapes: shapes in the 3D hangar, drawn over the client's armor overlay.

The armor overlay colours the vehicle after the scene's models, so it covers any model. The
client's debug drawer (the module DebugDrawer) draws in a pass of its own after it, so its
shapes stay over the overlay; tested against the scene's depth (zTest), they are hidden behind
the vehicle. Its shapes last one frame: SceneShapes puts its shapes again on every frame by
build(shapes) (follow) and draws them, so they follow what they are on, the vehicle's turret and
gun while they turn.

The debug drawer has cylinders, cones and spheres of one colour (a sphere stretched is an
ellipsoid); the others are made of cylinders: a dashed tube (dashes of _DASH meters and gaps), a
ring (_RING_STEPS short cylinders round an axis), a cut cone (_FRUSTUM_STEPS cylinders, each of
the radius at its middle): the debug drawer has none.
"""
from __future__ import absolute_import, division, print_function

import math

import BigWorld
import Math

from ...game.error_boundary import error_boundary

# Meters of a dash; the pieces of a ring and of a frustum.
_DASH = 0.1
_RING_STEPS = 40
_FRUSTUM_STEPS = 24
# Meters: a shorter piece is not drawn.
_SHORTEST = 1e-4


def unit(vector):
    """Return the vector made 1 meter long."""
    return vector * (1.0 / vector.length)


def cross(first, second):
    """Return the cross product of the two vectors."""
    return Math.Vector3(first.y * second.z - first.z * second.y,
                        first.z * second.x - first.x * second.z,
                        first.x * second.y - first.y * second.x)


def square_to(axis):
    """Return two unit vectors square to the axis and to each other, the same for every
    circle round the axis."""
    other = Math.Vector3(0.0, 1.0, 0.0) if abs(unit(axis).y) < 0.9 else Math.Vector3(1.0, 0.0, 0.0)
    first = unit(cross(axis, other))
    return first, unit(cross(axis, first))


class SceneShapes(object):
    """The shapes build(shapes) puts, drawn on every frame from follow() to clear()."""

    def __init__(self):
        # The shapes of the frame: ('cylinder', start, end, radius, colour) and ('sphere',
        # centre, diameter, colour), ('cone' or 'ellipsoid', matrix, colour).
        self._shapes = []
        self._build = None
        self._callback_id = None
        self._on_frame = error_boundary('SceneShapes: draw the frame', self._frame)

    def follow(self, build):
        """Put the shapes by build(shapes) and draw them, again on every frame."""
        self.clear()
        self._build = build
        self._callback_id = BigWorld.callback(0.0, self._on_frame)

    def clear(self):
        """Draw no shapes from the next frame."""
        self._build = None
        self._shapes = []
        if self._callback_id is not None:
            BigWorld.cancelCallback(self._callback_id)
            self._callback_id = None

    def tube(self, start, end, radius, colour):
        """A cylinder from start to end."""
        if (end - start).length >= _SHORTEST:
            self._shapes.append(('cylinder', start, end, radius, colour))

    def dashed(self, start, end, radius, colour):
        """A tube of dashes and gaps of _DASH meters from start, a dash first."""
        length = (end - start).length
        if length < _SHORTEST:
            return
        direction = (end - start) * (1.0 / length)
        for index in range(0, int(math.ceil(length / _DASH - 1e-6)), 2):
            self.tube(start + direction * (index * _DASH),
                      start + direction * min(length, (index + 1) * _DASH), radius, colour)

    def ring(self, centre, axis, ring_radius, radius, colour):
        """A circle of ring_radius round the axis through the centre."""
        first, second = square_to(axis)
        points = [centre + (first * math.cos(angle) + second * math.sin(angle)) * ring_radius
                  for angle in (2.0 * math.pi * index / _RING_STEPS
                                for index in range(_RING_STEPS))]
        for start, end in zip(points, points[1:] + points[:1]):
            self.tube(start, end, radius, colour)

    def frustum(self, start, end, start_radius, end_radius, colour):
        """A cylinder, a cone (end_radius 0) or a cut cone from start to end, the radius at each
        end."""
        if start_radius == end_radius:
            self.tube(start, end, start_radius, colour)
            return
        if end_radius == 0.0:
            # The tip is the cone's origin, the base is along its z.
            to_base = start - end
            self._placed('cone', end, to_base, start_radius, to_base.length, colour)
            return
        step = (end - start) * (1.0 / _FRUSTUM_STEPS)
        for index in range(_FRUSTUM_STEPS):
            share = (index + 0.5) / _FRUSTUM_STEPS
            self.tube(start + step * index, start + step * (index + 1),
                      start_radius + (end_radius - start_radius) * share, colour)

    def ellipsoid(self, centre, axis, radius, half_length, colour):
        """An ellipsoid round the axis (a vector): its radius across, its half along."""
        self._placed('ellipsoid', centre, axis, radius, 2.0 * half_length, colour)

    def sphere(self, centre, diameter, colour):
        """A ball of the diameter."""
        self._shapes.append(('sphere', centre, diameter, colour))

    def _placed(self, kind, origin, axis, radius, length, colour):
        # The debug drawer's cone or sphere, its origin at the point, its z along the axis. Both
        # are 1 meter wide and long as they are (seen in the game): the cone from its tip at the
        # origin to its base at z = 1, the sphere round the origin.
        scaling = Math.Matrix()
        scaling.setScale(Math.Vector3(2.0 * radius, 2.0 * radius, length))
        matrix = Math.Matrix()
        matrix.setRotateYPR(Math.Vector3(axis.yaw, axis.pitch, 0.0))
        matrix.preMultiply(scaling)
        matrix.translation = origin
        self._shapes.append((kind, matrix, colour))

    def _frame(self):
        # The next frame only after this one is drawn: an error stops the drawing, not logged
        # on every frame.
        self._callback_id = None
        self._shapes = []
        self._build(self)
        import DebugDrawer
        for shape in self._shapes:
            if shape[0] == 'cylinder':
                _, start, end, radius, colour = shape
                DebugDrawer.DebugDrawer().cylinder().colour(colour).zTest(True).endPoints(
                    start, end).radius(radius)
            elif shape[0] == 'cone':
                _, matrix, colour = shape
                DebugDrawer.DebugDrawer().cone().colour(colour).zTest(True).transform(matrix)
            elif shape[0] == 'ellipsoid':
                _, matrix, colour = shape
                DebugDrawer.DebugDrawer().sphere().colour(colour).zTest(True).transform(matrix)
            else:
                _, centre, diameter, colour = shape
                DebugDrawer.DebugDrawer().sphere().colour(colour).zTest(True).position(
                    centre).scale(Math.Vector3(diameter, diameter, diameter))
        self._callback_id = BigWorld.callback(0.0, self._on_frame)
