# -*- coding: utf-8 -*-
"""plain: a value of the client as JSON data, as it is: vectors as lists, matrices as translation and angles, named
tuples and the client's fixed dicts as objects, bytes that are not UTF-8 as hex, anything else as its repr."""
import Math

_MAX_DEPTH = 8


def plain(value, depth=0):
    if depth > _MAX_DEPTH:
        return repr(value)
    if value is None or isinstance(value, (bool, int, long, float, unicode)):
        return value
    if isinstance(value, str):
        try:
            return value.decode('utf-8')
        except UnicodeDecodeError:
            return {'hex': value.encode('hex')}
    if isinstance(value, (Math.Vector2, Math.Vector3, Math.Vector4)):
        return list(value)
    if isinstance(value, Math.Matrix):
        return {'translation': list(value.translation), 'yaw': value.yaw, 'pitch': value.pitch, 'roll': value.roll}
    if hasattr(value, '_asdict'):
        return plain(dict(value._asdict()), depth + 1)
    if isinstance(value, dict):
        return {unicode(key): plain(item, depth + 1) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(item, depth + 1) for item in value]
    # The client's own containers (FixedDict and Array of the entity definitions) are C types: they have keys() or
    # len() with indexes, not always __iter__ or __getitem__ as attributes.
    try:
        return {unicode(key): plain(value[key], depth + 1) for key in value.keys()}
    except Exception:
        pass
    try:
        return [plain(value[index], depth + 1) for index in range(len(value))]
    except Exception:
        pass
    return {'repr': repr(value), 'type': type(value).__name__}
