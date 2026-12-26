"""The card of a vehicle in the hit details: the player, the vehicle with its picture and its
modules of the battle that matter to the hit: the attacker's gun and the shell, the target's
turret (not of a vehicle without one) and gun. Over a module the client's tooltip of it shows.
Its script and style: components/VehicleCard/ of the page.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from gui.impl.backport import createTooltipData
from gui.Scaleform.genConsts.TOOLTIPS_CONSTANTS import TOOLTIPS_CONSTANTS
from gui.shared.gui_items.Vehicle import Vehicle
from helpers import int2roman

from ..client_names import (flag_image, original_type_cd, vehicle_image, vehicle_name,
                            vehicle_tier)
from ..vehicle_items import vehicle
from .fields_model import FieldsModel

_GUN_ICON = 'img://gui/maps/icons/modules/gun.png'
_TURRET_ICON = 'img://gui/maps/icons/modules/tower.png'
_SHELL_ICON = 'img://gui/maps/icons/shell/x64x64/%s.png'

# A module of a card: its icon, tier ('' for a shell), the shell's mode ('' without one); its
# compact descriptor and whether it is a shell, for the tooltip.
CardModule = namedtuple('CardModule', 'icon tier shell_mode compact_descr is_shell')


class CardModuleModel(FieldsModel):
    """View model of a module of a card. shellMode: 'standard', 'calibrated', '' when not
    known."""

    FIELDS = (('icon', ''), ('tier', ''), ('shellMode', ''))


class VehicleCardModel(FieldsModel):
    """View model of a card: its role, the player's name, the vehicle, '' when not known; its
    modules (CardModuleModel)."""

    FIELDS = (('role', ''), ('player', ''), ('vehicleName', ''), ('tier', ''), ('image', ''),
              ('flag', ''))
    ARRAYS = ('modules',)


def attacker_modules(vehicle_descriptor, shot, shell_mode):
    """Return the modules (CardModule) of the attacker's vehicle (compact descriptor, hex): its
    gun, the shell of the hit's shot (the client's), None when not known, in the mode of
    queries.hit_rows."""
    modules = [_gun(vehicle(vehicle_descriptor).gun)]
    if shot is not None:
        modules.append(CardModule(_SHELL_ICON % shot.shell.iconName, '', shell_mode or '',
                                  shot.shell.compactDescr, True))
    return modules


def target_modules(vehicle_descriptor):
    """Return the modules (CardModule) of the target's vehicle (compact descriptor, hex): its
    turret and gun."""
    descriptor = vehicle(vehicle_descriptor)
    modules = [_gun(descriptor.gun)]
    # The client's armor page tells a vehicle without a turret so.
    if len(descriptor.hull.fakeTurrets['lobby']) != len(descriptor.turrets):
        turret = descriptor.turret
        modules.insert(0, CardModule(_TURRET_ICON, int2roman(turret.level), '',
                                     turret.compactDescr, False))
    return modules


def vehicle_card(role, player, vehicle_descriptor, modules):
    """Return the VehicleCardModel of the role's name; player, vehicle_descriptor (compact
    descriptor, hex): None when not known."""
    card = VehicleCardModel()
    card.set_fields({'role': role, 'player': player or ''})
    if vehicle_descriptor is not None:
        type_cd = vehicle(vehicle_descriptor).type.compactDescr
        card.set_fields({
            'vehicleName': vehicle_name(type_cd),
            'tier': vehicle_tier(type_cd),
            'image': vehicle_image(type_cd),
            'flag': flag_image(type_cd),
        })
    card.set_array('modules', [_module_model(module) for module in modules])
    return card


def module_tooltip(vehicle_descriptor, module):
    """Return the client's tooltip (TooltipData) of the module (CardModule) of the vehicle
    (compact descriptor, hex); None for a maps training dummy: the client has no tooltips of its
    modules."""
    type_cd = vehicle(vehicle_descriptor).type.compactDescr
    if original_type_cd(type_cd) != type_cd:
        return None
    alias = (TOOLTIPS_CONSTANTS.ARMOR_INSPECTOR_SHELL if module.is_shell
             else TOOLTIPS_CONSTANTS.CONTEXT_VEHICLE_MODULE)
    item = Vehicle(strCompactDescr=vehicle_descriptor.decode('hex'))
    return createTooltipData(isSpecial=True, specialAlias=alias,
                             specialArgs=(module.compact_descr, item))


def _gun(gun):
    return CardModule(_GUN_ICON, int2roman(gun.level), '', gun.compactDescr, False)


def _module_model(module):
    model = CardModuleModel()
    model.set_fields({'icon': module.icon, 'tier': module.tier, 'shellMode': module.shell_mode})
    return model
