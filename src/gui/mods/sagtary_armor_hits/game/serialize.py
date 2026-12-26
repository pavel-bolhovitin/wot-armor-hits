"""to_json: a value of the client as JSON data; to_time: a time of the client; to_rounded: a
number or a vector of the client to some decimal places."""
from __future__ import absolute_import, division, print_function

import operator

import Math


def _text(value):
    # Text of the client is UTF-8; other bytes are written in hex.
    decoded = value.decode('utf-8', 'replace')
    return {'hex': value.encode('hex')} if unichr(0xFFFD) in decoded else decoded


def to_rounded(value, places):
    """Return the number, or each number of a vector as a list, rounded to the decimal places."""
    if isinstance(value, (Math.Vector2, Math.Vector3, Math.Vector4, list, tuple)):
        return [to_rounded(item, places) for item in value]
    # + 0.0 makes -0.0, a tiny negative number rounded, 0.0.
    return round(value, places) + 0.0


def to_time(seconds):
    """Return the time in milliseconds' precision, so JSON never has it with an exponent."""
    return to_rounded(seconds, 3)


def to_json(value):
    """Return the value as JSON data.

    Vectors and arrays are lists, named tuples and fixed dicts objects, bytes that are not UTF-8
    hex, anything unknown its repr.
    """
    if value is None or isinstance(value, (bool, int, long, float, unicode)):
        return value
    if isinstance(value, str):
        return _text(value)
    if isinstance(value, (Math.Vector2, Math.Vector3, Math.Vector4)):
        return list(value)
    if hasattr(value, '_asdict'):
        return to_json(value._asdict())
    # The client's own containers (FIXED_DICT, ARRAY) are C types, not dict and list.
    if hasattr(value, 'keys'):
        return {unicode(key): to_json(value[key]) for key in value.keys()}
    if isinstance(value, (set, frozenset)) or operator.isSequenceType(value):
        return [to_json(item) for item in value]
    return {'repr': repr(value)}
