"""The armor a hit's shell met on the hangar's vehicle, counted as the client's armor tooltip does:
the battle does not tell it.

The armor is what the shell's line meets from _BEFORE meters before the hit's first point on: a
part farther before it (a gun over the hull) is not what the shell hit. Of a modern high explosive
shell the client counts a spaced armor MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS times.

The 3-caliber rule: a shell does not ricochet at any angle off an armor thinner than a third of its
caliber (penetration_utils._shouldHitRicochet). HEAT shells have no such rule.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from gui.impl.lobby.vehicle_hub.sub_presenters.armor.penetration_utils import (
    calculatePenetrationInfo)
from gui.impl.lobby.vehicle_hub.sub_presenters.armor.utils import (getMaterialsAtCursor,
                                                                   stackMaterials)
from helpers.collisions import SegmentCollisionResultExt
from items.components.component_constants import (
    MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS)
from shared_utils.vehicle_utils import getMatinfo

# Meters of the shell's line looked along before and after the hit's first point; how far from the
# point the armor hit may be.
_RAY = 2.5
_BEFORE = 1.25
# How many times over the armor's thickness the caliber of a shell that does not ricochet is.
_OVERMATCH = 3

# A layer of the armor: its part (the client's VehicleArmorTags, a text), how many layers of the
# part are together (a track twice), its nominal armor in millimeters.
ArmorLayer = namedtuple('ArmorLayer', 'part count nominal')

# The armor of a hit in the order the shell met it: layers (ArmorLayer), the nominal and the
# effective armor of all of them in millimeters, the angle of the first one in degrees, the
# penetration chance in percent (None when the shell is not known), whether the 3-caliber rule
# keeps the shell from a ricochet off all of them.
HitArmor = namedtuple('HitArmor', 'layers nominal effective angle chance is_overmatch')


def hit_armor(entity, point, direction, shell_params):
    """Return the HitArmor of the hangar's vehicle entity where the shell's line meets it; None
    when there is no armor there or the collision model has not loaded yet.

    point, direction: the hit's first point and the shell's direction there, in the world.
    shell_params: the client's parameters of the shell (penetration_utils.ShellParams), None when
    not known.
    """
    collisions = entity.appearance.collisions
    if collisions is None:
        return None
    met = collisions.collideAllWorld(point - direction * _RAY, point + direction * _RAY)
    met = [collision for collision in met or () if collision[0] >= _RAY - _BEFORE]
    if not met or met[0][0] > _RAY + _BEFORE:
        return None
    descriptor = entity.typeDescriptor
    segments = [
        SegmentCollisionResultExt(distance, angle_cos, getMatinfo(
            entity, part, kind, descriptor.type.isWheeledVehicle), part)
        for distance, angle_cos, kind, part in met]
    materials = stackMaterials(getMaterialsAtCursor(entity, segments, shell_params),
                               descriptor.level)
    if not materials:
        return None
    penetration = calculatePenetrationInfo(shell_params, segments)
    factors = [_factor(material, shell_params) for material in materials]
    return HitArmor(
        layers=tuple(ArmorLayer(getattr(material.partName, 'value', material.partName),
                                material.count, int(round(material.nominalArmor)))
                     for material in materials),
        nominal=int(sum(round(material.nominalArmor) * factor
                        for material, factor in zip(materials, factors))),
        effective=int(round(sum(material.resArmor * factor
                                for material, factor in zip(materials, factors)))),
        angle=int(round(materials[0].viewAngle)),
        chance=None if penetration is None else penetration.chance,
        is_overmatch=_is_overmatch([segment.matInfo for segment in segments], shell_params))


def _is_overmatch(materials, shell_params):
    # The materials (MaterialInfo, None of a part without one) in the order the shell met them: it
    # goes on through the spaced armor to the first one that is not.
    if shell_params is None or not shell_params.shellCheckCaliberForRicochet:
        return False
    ricochet = []
    for material in materials:
        if material is None or not material.armor:
            continue
        if material.mayRicochet:
            ricochet.append(material)
        if material.vehicleDamageFactor:
            break
    return bool(ricochet) and all(
        material.checkCaliberForRicochet
        and material.armor * _OVERMATCH < shell_params.shellCaliber for material in ricochet)


def _factor(material, shell_params):
    if material.isSpacedArmor and shell_params is not None and shell_params.useHEShell:
        return MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS
    return 1
