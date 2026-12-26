# -*- coding: utf-8 -*-
"""The hit details, on the right of the page: the attacker and the target of the chosen hit
(vehicle_card.py), its numbers in sections, the modules and the crew it damaged
(damaged_devices.py).

The sections: the damage and the shell's average; the penetration at the distance of the hit, the
shell's average, what the distance took off it, the chance; the armor the shell met, its nominal
one, what the angle added; the angle, the shell's ricochet angle, or that there is no ricochet
by the 3-caliber rule instead, and the caliber; the distance; the critical damage, of a hit by the
recorder with what the client names of it. The numbers of the shell are those of the attacker's
gun with the hit's shell kind, without the shell's mode. The penetration at the distance, the
armor, the angle and the chance are not of the battle: the client counts them now (isCounted), the
armor and the angle on the hangar's vehicle (ui/hangar/hit_armor.py), some frames after the hit is
chosen.

The names are the client's (ui/client_names.py) but the cards' roles, 'No ricochet', 'Track(s)',
'Wheel(s)' and 'Module or crew' (ui/texts.py). Its script and style: components/HitDetails/ of
the page, with its parts.
"""
from __future__ import absolute_import, division, print_function

import math

from gui.impl.gen import R
from gui.shared.utils.functions import getShellImpactParams
from helpers_common import computePiercingPowerAtDist

from ...queries.dealt_crits import AMMO_BAY, GUN
from ..client_names import armor_part_text, hit_value_text, is_spg, shell_text
from ..texts import text
from ..vehicle_items import hit_shot, vehicle
from .damaged_devices import damaged_devices
from .fields_model import FieldsModel
from .vehicle_card import attacker_modules, module_tooltip, target_modules, vehicle_card

_HIGH_EXPLOSIVE = 'HIGH_EXPLOSIVE'
# A value that is not known.
_NONE = u'—'
# The icons of what a hit by the recorder damaged: the modules with a white glow, as the client
# does not tell whether they are critical or destroyed, but the ammo rack that blew up.
_DEALT_ICON = 'img://gui/maps/sagtary_armor_hits/modules/%s.png'


class SectionRowModel(FieldsModel):
    """View model of a row under a section: a value, or an icon in its place, and its name.
    count: how many of it there are, shown after the name from 2 on. isCounted: the value is not
    of the battle."""

    FIELDS = (('valueText', ''), ('icon', ''), ('label', ''), ('count', 0), ('isCounted', False))


class SectionModel(FieldsModel):
    """View model of a section: its kind ('damage', 'penetration', 'armor', 'angle', 'distance',
    'crits'), its value and name, whether it is marked, its rows (SectionRowModel)."""

    FIELDS = (('kind', ''), ('valueText', ''), ('title', ''), ('isCounted', False),
              ('isMarked', False))
    ARRAYS = ('rows',)


class HitDetailsModel(FieldsModel):
    """View model of the hit details, shown with a chosen hit.

    isKill: the hit destroyed its target, the damage has the icon of a kill. shellText,
    isGoldShell, isSpgShell: the shell's plate, as in the hits list. vehicles: the cards of the
    attacker and the target (VehicleCardModel). sections: SectionModel. devices, tankParts:
    DeviceModel, TankPartModel of the last section, none when nothing was damaged.
    tooltipContentId, tooltipDecoratorId: the client's tooltip window of a card's module, which
    the page asks for with {vehicle, module}, their indexes.
    """

    FIELDS = (('isVisible', False), ('isKill', False), ('shellText', ''),
              ('isGoldShell', False), ('isSpgShell', False), ('tooltipContentId', 0),
              ('tooltipDecoratorId', 0))
    ARRAYS = ('vehicles', 'sections', 'devices', 'tankParts')


class HitDetailsPresenter(object):
    """Shows the chosen hit in the model; scene: ui.hangar.scene.HangarScene, which finds the
    armor the hit's shell met."""

    def __init__(self, model, scene):
        self._model = model
        self._scene = scene
        # The chosen hit (queries.hit_rows.HitRow), None without one.
        self._row = None
        # Of each card: the vehicle's compact descriptor (hex), its modules (CardModule).
        self._cards = ()
        window = R.views.common.tooltip_window
        model.set_fields({
            'tooltipContentId': window.backport_tooltip_content.BackportTooltipContent(),
            'tooltipDecoratorId': window.tooltip_window.TooltipWindow()})

    def show(self, row):
        """Show the hit (queries.hit_rows.HitRow), already shown in the scene; None hides the
        details."""
        self._row = row
        self.update()

    def update(self):
        """Show the hit again: the scene has found its armor."""
        row = self._row
        if row is None:
            self._model.set_fields({'isVisible': False})
            return
        details = row.details
        shot = hit_shot(row.attacker_vehicle_descriptor, row.shell_kind, row.is_gold_shell)
        attacker, target = row.attacker_vehicle_descriptor, row.target_vehicle_descriptor
        self._cards = (
            (attacker, [] if attacker is None
             else attacker_modules(attacker, shot, row.shell_mode)),
            (target, [] if target is None else target_modules(target)))
        devices, tank_parts = [], []
        if details.device_damage is not None:
            devices, tank_parts = damaged_devices(target, details.device_damage)
        roles = ((text('shooter'), details.attacker_name), (text('target'), details.target_name))
        with self._model.transaction():
            self._model.set_fields({
                'isVisible': True,
                'isKill': row.is_kill,
                'shellText': '' if row.shell_kind is None else shell_text(row.shell_kind),
                'isGoldShell': bool(row.is_gold_shell),
                'isSpgShell': (row.attacker_vehicle_type_cd is not None
                               and is_spg(row.attacker_vehicle_type_cd)),
            })
            self._model.set_array('vehicles', [
                vehicle_card(role, player, descriptor, modules)
                for (role, player), (descriptor, modules) in zip(roles, self._cards)])
            self._model.set_array('sections', _sections(row, shot, self._scene.hit_armor))
            self._model.set_array('devices', devices)
            self._model.set_array('tankParts', tank_parts)

    def tooltip(self, vehicle_index, module_index):
        """Return the client's tooltip (TooltipData) of the module of the card, None without
        one."""
        descriptor, modules = self._cards[vehicle_index]
        return module_tooltip(descriptor, modules[module_index])


def _sections(row, shot, armor):
    # The shot (the client's) and the armor (hit_armor.HitArmor) are None when not known.
    distance = row.details.distance
    sections = [_damage(row, shot)]
    if shot is not None:
        sections.append(_penetration(row, shot, distance, armor))
    sections += [
        _armor(armor),
        _angle(row, shot, armor),
        _section('distance', _NONE if distance is None else _whole(distance)),
        _crits(row),
    ]
    return sections


def _damage(row, shot):
    rows = []
    if shot is not None:
        rows.append(_row(_whole(shot.shell.armorDamage[0]), 'average_damage'))
    return _section('damage', _whole(row.damage), rows, is_marked=True)


def _penetration(row, shot, distance, armor):
    # A high explosive shell loses no penetration on its way.
    average = int(round(shot.piercingPower[0]))
    value = average
    is_counted = distance is not None and row.shell_kind != _HIGH_EXPLOSIVE
    rows = []
    if is_counted:
        value = int(round(computePiercingPowerAtDist(shot.piercingPower, distance)))
        rows += [_row(_whole(average), 'average_penetration'),
                 _row(_whole(value - average), 'distance_modifier', is_counted=True)]
    if armor is not None and armor.chance is not None:
        rows.append(_row('%d%%' % armor.chance, 'penetration_chance', is_counted=True))
    return _section('penetration', _whole(value), rows, is_counted, is_marked=True)


def _armor(armor):
    if armor is None:
        return _section('armor', _NONE)
    # One layer: '75 Nominal Armor (Hull)'; more: '55 Nominal Armor (25 Chassis + 30 Hull)'.
    is_one = len(armor.layers) == 1
    layers = u' + '.join(
        (u'' if is_one else u'%d ' % layer.nominal) + _client_text(armor_part_text(layer.part))
        + (u' x%d' % layer.count if layer.count > 1 else u'') for layer in armor.layers)
    nominal = _client_text(hit_value_text('nominal_armor'))
    return _section('armor', _whole(armor.effective), [
        _row_of(_whole(armor.nominal), u'%s (%s)' % (nominal, layers), is_counted=True),
        _row('%+d' % (armor.effective - armor.nominal), 'armor_from_angle', is_counted=True),
    ], is_counted=True)


def _angle(row, shot, armor):
    rows = []
    if shot is not None:
        ricochet_cos = getShellImpactParams(shot.shell.type)[0]
        if armor is not None and armor.is_overmatch:
            # Instead of the ricochet angle: the shell has none on this armor.
            rows.append(_row_of('', u'%s (%s)' % (
                text('no_ricochet'), _client_text(hit_value_text('three_caliber_rule')))))
        elif row.shell_kind != _HIGH_EXPLOSIVE and ricochet_cos > 0.0:
            rows.append(_row(u'> %d°' % round(math.degrees(math.acos(ricochet_cos))),
                             'ricochet_angle'))
        rows.append(_row('%g' % shot.shell.caliber, 'caliber'))
    if armor is None:
        return _section('angle', _NONE, rows)
    return _section('angle', u'%d°' % armor.angle, rows, is_counted=True)


def _crits(row):
    rows = []
    is_marked = row.has_crits
    dealt = row.details.dealt_crits
    # What a hit on the recorder damaged is under the section (damaged_devices.py).
    if dealt is not None:
        rows += [_dealt_module(row, kind) for kind in dealt.kinds]
        if dealt.is_fire:
            is_marked = True
            rows.append(_dealt_row(hit_value_text('fire'), 'fire'))
        if dealt.others != 0:
            rows.append(_dealt_row(text('module_or_crew'), count=dealt.others or 0))
    return _section('crits', _NONE if row.crits is None else _whole(row.crits), rows,
                    is_marked=is_marked)


def _dealt_module(row, kind):
    if kind == AMMO_BAY:
        # The one module known to be destroyed: the damage panel's icon of the state.
        return _dealt_row(hit_value_text('ammo_bay_destroyed'), 'ammoBay_red')
    if kind == GUN:
        return _dealt_row(hit_value_text('gun'), 'gun_white')
    descriptor = row.target_vehicle_descriptor
    if descriptor is not None and vehicle(descriptor).type.isWheeledVehicle:
        return _dealt_row(text('wheels'), 'wheel_white')
    return _dealt_row(text('tracks'), 'chassis_white')


def _dealt_row(label, icon=None, count=0):
    model = _row_of('', label)
    model.set_fields({'icon': '' if icon is None else _DEALT_ICON % icon, 'count': count})
    return model


def _whole(number):
    return '%d' % round(number)


def _client_text(client_text):
    # The client gives its texts as bytes or as unicode.
    return client_text.decode('utf-8') if isinstance(client_text, bytes) else client_text


def _section(kind, value, rows=(), is_counted=False, is_marked=False):
    model = SectionModel()
    model.set_fields({'kind': kind, 'valueText': value, 'title': hit_value_text(kind),
                      'isCounted': is_counted, 'isMarked': is_marked})
    model.set_array('rows', rows)
    return model


def _row(value, name, is_counted=False):
    return _row_of(value, hit_value_text(name), is_counted)


def _row_of(value, label, is_counted=False):
    model = SectionRowModel()
    model.set_fields({'valueText': value, 'label': label, 'isCounted': is_counted})
    return model
