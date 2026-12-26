"""Snapshots: where the vehicles were at each moment of a hit, kept as columns."""
from __future__ import absolute_import, division, print_function

from bisect import bisect_left
from collections import OrderedDict, namedtuple

from .columns import FLOAT, Columns, checked, index_in, rows
from .record import Record


class ShellParamsSwitcherStatus(Record, namedtuple('ShellParamsSwitcherStatus', (
        'state', 'end_time'))):
    """The state of the shell params switcher and when it ends."""

    __slots__ = ()


class ShellParamsSwitcherPublicStatus(Record, namedtuple('ShellParamsSwitcherPublicStatus', (
        'is_active', 'last_active_shot_timestamp'))):
    """Whether the calibrated mode is on and when the last shot in it was."""

    __slots__ = ()


class ShellParamsSwitcher(Record, namedtuple('ShellParamsSwitcher', ('status', 'public_status'))):
    """The vehicle's shell params switcher (standard or calibrated shots)."""

    __slots__ = ()
    NESTED = {'status': ShellParamsSwitcherStatus,
              'public_status': ShellParamsSwitcherPublicStatus}


class SnapshotVehicle(Record, namedtuple('SnapshotVehicle', (
        'battle_player_id', 'is_visible', 'is_alive', 'position_x', 'position_y', 'position_z',
        'rotation_x', 'rotation_y', 'rotation_z', 'health', 'turret_rotation_y',
        'gun_rotation_x', 'shell_params_switcher'))):
    """Where a vehicle was and, when is_visible is 1 (the client has its entity), its state.

    health: when is_visible is 0, the last one the client knew, the full one of a vehicle it has
    not seen yet.
    """

    __slots__ = ()
    NESTED = {'shell_params_switcher': ShellParamsSwitcher}


class Snapshot(Record, namedtuple('Snapshot', (
        'server_time', 'camera_rotation_x', 'camera_rotation_y', 'vehicles'))):
    """All vehicles the client knew of at one moment."""

    __slots__ = ()
    NESTED = {'vehicles': SnapshotVehicle}


# The columns of the moments, and of the vehicles' rows: snapshot_index is the row's moment.
_MOMENT_TYPES = OrderedDict([
    ('server_time', FLOAT), ('camera_rotation_x', FLOAT), ('camera_rotation_y', FLOAT)])
_VEHICLE_TYPES = OrderedDict([
    ('snapshot_index', 'i'), ('battle_player_id', 'i'), ('is_visible', 'b'), ('is_alive', 'b'),
    ('position_x', FLOAT), ('position_y', FLOAT), ('position_z', FLOAT),
    ('rotation_x', FLOAT), ('rotation_y', FLOAT), ('rotation_z', FLOAT),
    ('health', 'i'), ('turret_rotation_y', FLOAT), ('gun_rotation_x', FLOAT),
    ('shell_params_switcher', None)])


class Snapshots(object):
    """The snapshots of a battle, in time order, kept as columns.

    The moments' columns have a row for each snapshot; the vehicles' columns a row for each
    vehicle of each snapshot, in the snapshots' order. A snapshot (Snapshot) is made when it is
    read.
    """

    def __init__(self):
        self._moments = Columns(_MOMENT_TYPES)
        self._vehicles = Columns(_VEHICLE_TYPES)

    def __len__(self):
        return len(self._moments)

    def __getitem__(self, index):
        """Return the snapshot; a negative index counts from the end."""
        index = index_in(index, len(self))
        vehicles = []
        for row in self._vehicles.rows_of('snapshot_index', index):
            fields = self._vehicles.row(row)
            del fields['snapshot_index']
            vehicles.append(SnapshotVehicle(**fields))
        return Snapshot(vehicles=tuple(vehicles), **self._moments.row(index))

    def __iter__(self):
        return (self[index] for index in range(len(self)))

    def at(self, server_time):
        """Return the snapshot of the moment; None without one."""
        times = self._moments.column('server_time')
        index = bisect_left(times, server_time)
        if index < len(times) and times[index] == server_time:
            return self[index]
        return None

    def add(self, server_time, seen):
        """Add the vehicles the client knew of (events.SnapshotSeen), once for a moment."""
        times = self._moments.column('server_time')
        if not times or times[-1] != server_time:
            self._append(Snapshot(server_time, **seen._asdict()))

    def _append(self, snapshot):
        index = len(self)
        self._moments.append(snapshot._asdict())
        for vehicle in snapshot.vehicles:
            self._vehicles.append(dict(vehicle._asdict(), snapshot_index=index))

    def to_dict(self):
        """Return the snapshots as JSON data: the moments' columns and the vehicles' columns."""
        data = self._moments.to_dict()
        data['vehicles'] = self._vehicles.to_dict()
        return data

    @classmethod
    def from_dict(cls, data):
        """Make the snapshots from their JSON data."""
        moments = dict(checked(data, list(_MOMENT_TYPES) + ['vehicles']))
        vehicles = {}
        for row in rows(checked(moments.pop('vehicles'), _VEHICLE_TYPES)):
            vehicles.setdefault(row.pop('snapshot_index'), []).append(row)
        snapshots = cls()
        for index, moment in enumerate(rows(moments)):
            snapshots._append(Snapshot.from_dict(dict(moment, vehicles=vehicles.pop(index, []))))
        if vehicles:
            raise ValueError('vehicles of no snapshot: %r' % sorted(vehicles))
        return snapshots
