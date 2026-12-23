"""The modules and the crew of the recorder's vehicle in the hit details, laid out as the battle's
damage panel: the module kinds in two columns with the vehicle seen from above between them, its
tracks or wheels on it; the crew members in a row under them. Each one is in the state this hit
left it in, not in that of the hits before it. Its script and style: components/DamagedDevices/
of the page.
"""
from __future__ import absolute_import, division, print_function

from gui import TANKMEN_ROLES_ORDER_DICT
from gui.battle_control.vehicle_getter import getCrewMainRolesWithIndexes, hasTurretRotator

from ...queries.codes import CRITICAL, DESTROYED
from ...queries.device_damage import CHASSIS, NORMAL, device_kind
from ..vehicle_items import vehicle
from .fields_model import FieldsModel

# The groups of the cells: the module kinds of the damage panel (VEHICLE_GUI_ITEMS) in its order,
# in two columns, and the crew.
_COLUMNS = (('left', ('engine', 'ammoBay', 'gun', 'turretRotator')),
            ('right', (CHASSIS, 'surveyingDevice', 'radio', 'fuelTank')))
_CREW = 'crew'
# The tracks on the vehicle: (the page's name of a part, the module). With a track within a track
# each side has the main one outside and the reserve one, on which the vehicle goes on, inside.
_TRACKS = (('trackLeft', 'leftTrack0'), ('trackRight', 'rightTrack0'))
_DOUBLE_TRACKS = (('trackLeftMain', 'leftTrack1'), ('trackLeftReserve', 'leftTrack0'),
                  ('trackRightReserve', 'rightTrack0'), ('trackRightMain', 'rightTrack1'))
# The mod's icons are copies of the damage panel's, a color for each state.
_ICON = 'img://gui/maps/sagtary_armor_hits/modules/%s%s.png'
_ICON_COLORS = {NORMAL: '', CRITICAL: '_orange', DESTROYED: '_red'}


class DeviceModel(FieldsModel):
    """View model of a cell: its icon, its group ('left', 'right', 'crew'), its state
    (queries.device_damage.STATES)."""

    FIELDS = (('icon', ''), ('group', ''), ('state', ''))


class TankPartModel(FieldsModel):
    """View model of a track or a wheel on the vehicle: its name, for a wheel its row from the
    front and how many rows there are, its state."""

    FIELDS = (('name', ''), ('row', 0), ('rowCount', 1), ('state', ''))


def damaged_devices(vehicle_descriptor, damage):
    """Return ([DeviceModel], [TankPartModel]) of the vehicle (compact descriptor, hex) after the
    hit's queries.device_damage.DeviceDamage; none of them when the hit damaged nothing."""
    if not damage.kinds:
        return [], []
    descriptor = vehicle(vehicle_descriptor)
    kinds, devices = dict(damage.kinds), dict(damage.devices)
    cells = [_cell(_icon_name(kind, descriptor), group, kinds.get(kind, NORMAL))
             for group, column in _COLUMNS for kind in column
             if kind != 'turretRotator' or hasTurretRotator(descriptor)]
    told_apart = set(device_kind(name) for name in devices)
    members = getCrewMainRolesWithIndexes(descriptor.type.crewRoles)
    for member in TANKMEN_ROLES_ORDER_DICT['enum']:
        if member in members:
            role = device_kind(member)
            # Which one of a role is not always told: then all of them are.
            state = devices.get(member) if role in told_apart else kinds.get(role)
            cells.append(_cell(role, _CREW, state or NORMAL))
    return cells, _tank_parts(descriptor, devices)


def _icon_name(kind, descriptor):
    return 'wheel' if kind == CHASSIS and descriptor.type.isWheeledVehicle else kind


def _cell(icon, group, state):
    model = DeviceModel()
    model.set_fields({'icon': _ICON % (icon, _ICON_COLORS[state]), 'group': group,
                      'state': state})
    return model


def _tank_parts(descriptor, devices):
    if not descriptor.type.isWheeledVehicle:
        tracks = _DOUBLE_TRACKS if descriptor.isTrackWithinTrack else _TRACKS
        return [_tank_part(name, 0, 1, devices.get(track, NORMAL)) for name, track in tracks]
    # The wheels' numbers go down from the front, the even ones are on the left (the damage
    # panel's WheelRotator).
    config = descriptor.chassis.generalWheelsAnimatorConfig
    row_count = config.getNonTrackWheelsCount() // 2
    parts = []
    for row in range(row_count):
        left = (row_count - row - 1) * 2
        for name, number in (('wheelLeft', left), ('wheelRight', left + 1)):
            parts.append(_tank_part(name, row, row_count,
                                    devices.get('wheel%d' % number, NORMAL)))
    return parts


def _tank_part(name, row, row_count, state):
    model = TankPartModel()
    model.set_fields({'name': name, 'row': row, 'rowCount': row_count, 'state': state})
    return model
