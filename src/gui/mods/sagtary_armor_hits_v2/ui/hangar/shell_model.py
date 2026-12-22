"""The mod's shell models and the shooter's sight, drawn with the scene shapes (shapes.py).

A shell kind has its own shape and colours, easy to tell apart, not a real shell: the shapes of
the client's pictures of the kinds (gui/maps/icons/shell/large/) made of simple cylinders, cones
and cut cones, each part of one colour; rings and bands lie flush with their body. Each kind has
a wide band of the colour behind its picture: armor piercing red, composite rigid black, HEAT
yellow, high explosive orange, armor piercing high explosive blue. A smoke shell has no model.

A shell is as wide as its caliber, but never below _MIN_CALIBER, so a small one stays seen; the
client's largest caliber is 240 mm. One of a caliber not known is in the middle of these two.

The sight is the shooter view button's icon in the scene: a circle square to the shell's way,
four short lines across it at its sides, a dot in its middle.
"""
from __future__ import absolute_import, division, print_function

from .shapes import square_to

# Millimeters: a smaller caliber is drawn this wide.
_MIN_CALIBER = 100
# Millimeters: the width for a caliber not known.
_MIDDLE_CALIBER = 170

# The colours, ARGB.
_STEEL = 0xFF8A8F94
_LIGHT = 0xFFAEB3B8
_COPPER = 0xFFB4643C
_GREEN = 0xFF55694A
_SILVER = 0xFFDADDE0
_RED = 0xFFC8282D
_BLACK = 0xFF1E1E1E
_YELLOW = 0xFFE6B41E
_ORANGE = 0xFFD2641E
_BLUE = 0xFF2D64BE
_WHITE = 0xFFFFFFFF


def _explosive(band):
    # Green: a tail narrowing to the bottom, copper, the band, a long nose of two cones, a white
    # top and a small black tip.
    return ((0.0, 0.3, 0.42, 0.49, _GREEN), (0.3, 0.62, 0.49, 0.49, _GREEN),
            (0.62, 0.84, 0.49, 0.49, _COPPER), (0.84, 2.0, 0.49, 0.49, _GREEN),
            (2.0, 2.7, 0.49, 0.49, band), (2.7, 2.85, 0.49, 0.49, _GREEN),
            (2.85, 3.85, 0.48, 0.31, _GREEN), (3.85, 4.39, 0.31, 0.155, _GREEN),
            (4.39, 4.86, 0.155, 0.07, _SILVER), (4.86, 4.96, 0.05, 0.05, _BLACK))


# The parts of the shells by kind (a name of SHELL_TYPES_LIST): (start, end, radius at the
# start, radius at the end, colour), along the shell from its tail, in its widths.
_KINDS = {
    # Steel: a tail, a base, copper, a body, the red band, a pointed cone.
    'ARMOR_PIERCING': (
        (0.0, 0.18, 0.15, 0.15, _STEEL), (0.18, 0.78, 0.45, 0.45, _STEEL),
        (0.78, 0.96, 0.47, 0.47, _COPPER), (0.96, 1.9, 0.47, 0.47, _STEEL),
        (1.9, 2.6, 0.47, 0.47, _RED), (2.6, 3.93, 0.46, 0.0, _STEEL)),
    # A steel sabot with two copper rings, a thin neck, a light ring as wide as the sabot, a
    # straight cone with the black band in its middle: three cones in one another, steel, black,
    # steel, each a hundredth of the width over the one before, so only its own piece is seen.
    'ARMOR_PIERCING_CR': (
        (0.0, 0.36, 0.48, 0.48, _STEEL), (0.36, 0.46, 0.48, 0.48, _COPPER),
        (0.46, 0.62, 0.48, 0.48, _STEEL), (0.62, 0.72, 0.48, 0.48, _COPPER),
        (0.72, 0.86, 0.48, 0.48, _STEEL), (0.86, 1.52, 0.26, 0.26, _STEEL),
        (1.52, 1.7, 0.47, 0.47, _LIGHT), (1.7, 2.772, 0.44, 0.0, _STEEL),
        (1.9, 2.796, 0.368, 0.0, _BLACK), (2.4, 2.82, 0.172, 0.0, _STEEL)),
    # Steel: a base, copper, a body, the yellow band, a round nose (_ROUND_NOSES), a thin tip.
    'HOLLOW_CHARGE': (
        (0.0, 0.18, 0.36, 0.36, _STEEL), (0.18, 0.9, 0.45, 0.45, _STEEL),
        (0.9, 1.06, 0.45, 0.45, _COPPER), (1.06, 2.2, 0.45, 0.45, _STEEL),
        (2.2, 2.95, 0.45, 0.45, _YELLOW), (2.95, 3.15, 0.43, 0.43, _STEEL),
        (3.6, 3.91, 0.09, 0.09, _STEEL)),
    'HIGH_EXPLOSIVE': _explosive(_ORANGE),
    # The client draws it as the high explosive shell with a blue band behind it.
    'ARMOR_PIERCING_HE': _explosive(_BLUE),
}
# The round noses, half an ellipsoid out of the body: (its middle from the tail, radius, length,
# colour) in the shell's widths.
_ROUND_NOSES = {'HOLLOW_CHARGE': (3.15, 0.43, 0.5, _STEEL)}

# Meters: the sight's radius, its lines' radius, its short lines from and to the middle in its
# radius, its dot's diameter.
_SIGHT_RADIUS = 0.1
_SIGHT_LINE = 0.005
_SIGHT_MARKS = (0.6, 1.25)
_SIGHT_DOT = 0.02


def has_model(kind):
    """Whether the shell kind (a name of SHELL_TYPES_LIST, None when not known) has a model."""
    return kind in _KINDS


def put_shell(shapes, tip, direction, caliber, kind):
    """Put the model of the shell kind into the shapes (shapes.SceneShapes): its tip at the
    point, flying along the direction (a unit vector); caliber in millimeters, None when not
    known."""
    width = max(caliber or _MIDDLE_CALIBER, _MIN_CALIBER) / 1000.0
    parts = _KINDS[kind]
    tail = tip - direction * (parts[-1][1] * width)
    for start, end, start_radius, end_radius, colour in parts:
        shapes.frustum(tail + direction * (start * width), tail + direction * (end * width),
                       start_radius * width, end_radius * width, colour)
    if kind in _ROUND_NOSES:
        middle, radius, length, colour = _ROUND_NOSES[kind]
        shapes.ellipsoid(tail + direction * (middle * width), direction, radius * width,
                         length * width, colour)


def put_sight(shapes, centre, direction):
    """Put the sight into the shapes: its middle at the point, square to the direction."""
    shapes.ring(centre, direction, _SIGHT_RADIUS, _SIGHT_LINE, _WHITE)
    inner, outer = (_SIGHT_RADIUS * share for share in _SIGHT_MARKS)
    for axis in square_to(direction):
        for side in (axis, axis * -1.0):
            shapes.tube(centre + side * inner, centre + side * outer, _SIGHT_LINE, _WHITE)
    shapes.sphere(centre, _SIGHT_DOT, _WHITE)
