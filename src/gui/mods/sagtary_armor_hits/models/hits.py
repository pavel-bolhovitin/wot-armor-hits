"""Hits: the shells that hit a vehicle and the bursts near it, kept as columns."""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict, namedtuple

from .columns import FLOAT, Columns, checked, index_in, rows
from .record import Record

# The kind of a hit (ShotHit.kind, ExplosionHit.kind).
SHOT = 0
EXPLOSION = 1


class HitPoint(Record, namedtuple('HitPoint', (
        'part_index', 'parent_part_index', 'start_x', 'start_y', 'start_z', 'end_x', 'end_y',
        'end_z', 'hit_effect_code', 'hit_type', 'shell_type', 'caliber'))):
    """A point of a hit, decoded by the client at the hit."""

    __slots__ = ()


class ShotHit(Record, namedtuple('ShotHit', (
        'kind', 'server_time', 'target_battle_player_id', 'attacker_battle_player_id',
        'hit_points', 'effects_index', 'prefab_eff_index', 'damage', 'damage_factor',
        'last_material_is_shield', 'shell_velocity', 'gun_installation_index'))):
    """A shell hit a vehicle (kind SHOT); a point the client could not decode is None."""

    __slots__ = ()
    NESTED = {'hit_points': HitPoint}


class ExplosionHit(Record, namedtuple('ExplosionHit', (
        'kind', 'server_time', 'target_battle_player_id', 'attacker_battle_player_id',
        'center_x', 'center_y', 'center_z', 'effects_index', 'damage', 'damage_factor',
        'gun_installation_index'))):
    """A high explosive shell burst near a vehicle or on it (kind EXPLOSION)."""

    __slots__ = ()


_CLASSES = {SHOT: ShotHit, EXPLOSION: ExplosionHit}

# The columns of the hits: the fields of both kinds, None where the hit's kind has not the field.
_HIT_TYPES = OrderedDict([
    ('kind', 'b'), ('server_time', FLOAT), ('target_battle_player_id', 'i'),
    ('attacker_battle_player_id', 'i'), ('effects_index', 'i'), ('prefab_eff_index', 'i'),
    ('damage', 'i'), ('damage_factor', 'i'), ('last_material_is_shield', 'b'),
    ('shell_velocity', FLOAT), ('gun_installation_index', 'i'),
    ('center_x', FLOAT), ('center_y', FLOAT), ('center_z', FLOAT)])
# The columns of the shots' points: hit_index is the point's hit.
_POINT_TYPES = OrderedDict([
    ('hit_index', 'i'), ('part_index', 'i'), ('parent_part_index', 'i'),
    ('start_x', FLOAT), ('start_y', FLOAT), ('start_z', FLOAT),
    ('end_x', FLOAT), ('end_y', FLOAT), ('end_z', FLOAT),
    ('hit_effect_code', 'i'), ('hit_type', 'i'), ('shell_type', 'i'), ('caliber', FLOAT)])


def _point(fields):
    # A point the client could not decode is a row of None.
    if all(value is None for value in fields.values()):
        return None
    return fields


class Hits(object):
    """The battle's hits (ShotHit, ExplosionHit) in their order, kept as columns.

    The hits' columns have a row for each hit; the points' columns a row for each point of a
    shot, in the hits' order, hit_index the point's hit. A hit is made when it is read.
    """

    def __init__(self):
        self._hits = Columns(_HIT_TYPES)
        self._points = Columns(_POINT_TYPES)

    def __len__(self):
        return len(self._hits)

    def __getitem__(self, index):
        """Return the hit; a negative index counts from the end."""
        index = index_in(index, len(self))
        fields = self._hits.row(index)
        record_class = _CLASSES[fields['kind']]
        if record_class is ShotHit:
            fields['hit_points'] = tuple(self._read_point(row)
                                         for row in self._points.rows_of('hit_index', index))
        return record_class(**{name: fields[name] for name in record_class._fields})

    def _read_point(self, row):
        fields = self._points.row(row)
        del fields['hit_index']
        point = _point(fields)
        return None if point is None else HitPoint(**point)

    def __iter__(self):
        return (self[index] for index in range(len(self)))

    def append(self, hit):
        """Add the hit (ShotHit or ExplosionHit) at the end."""
        index = len(self)
        row = dict.fromkeys(_HIT_TYPES)
        row.update(hit._asdict())
        self._hits.append(row)
        if hit.kind == SHOT:
            for point in hit.hit_points:
                fields = dict.fromkeys(_POINT_TYPES)
                if point is not None:
                    fields.update(point._asdict())
                fields['hit_index'] = index
                self._points.append(fields)

    def to_dict(self):
        """Return the hits as JSON data: the hits' columns and the points' columns."""
        data = self._hits.to_dict()
        data['hit_points'] = self._points.to_dict()
        return data

    @classmethod
    def from_dict(cls, data):
        """Make the hits from their JSON data; a field the hit's kind has not, but None, is a
        ValueError."""
        data = dict(checked(data, list(_HIT_TYPES) + ['hit_points']))
        points = {}
        for row in rows(checked(data.pop('hit_points'), _POINT_TYPES)):
            points.setdefault(row.pop('hit_index'), []).append(_point(row))
        hits = cls()
        for index, row in enumerate(rows(data)):
            record_class = _CLASSES[row['kind']]
            others = sorted(name for name, value in row.items()
                            if name not in record_class._fields and value is not None)
            if others:
                raise ValueError('%s with %r' % (record_class.__name__, others))
            fields = {name: row[name] for name in record_class._fields if name in row}
            if record_class is ShotHit:
                fields['hit_points'] = points.pop(index, [])
            hits.append(record_class.from_dict(fields))
        if points:
            raise ValueError('points of no shot: %r' % sorted(points))
        return hits
