"""The client's names, pictures and texts for the ids a battle keeps, in the client's language.

A battle can be of another version of the game: a map or a vehicle type the client does not have
has no name and no picture. The other functions of a vehicle type need one the client has.
"""
from __future__ import absolute_import, division, print_function

import re

import ArenaType
import ResMgr
from gui.impl import backport
from helpers import i18n, int2roman
from items import vehicles

# The map's picture, 100 x 60, by the map's folder.
_MAP_IMAGE = 'img://gui/maps/icons/map/small/%s.png'
# The map seen from above, 300 x 300, by the map's folder, and the gameplay's own one, which the
# client's lobby minimap takes first (MinimapLobby).
_MINIMAP_IMAGE = 'gui/maps/icons/map/%s.png'
_GAMEPLAY_MINIMAP_IMAGE = 'gui/maps/icons/map/%s/%s.png'
# The client's title of the minimap (its group in the game settings).
_MINIMAP_TITLE = '#settings:game/fieldset/headerMinimap'
# The client's texts of the results (the event boards' summary, without "!"); R.strings does not
# declare them.
_RESULTS = {
    'win': '#event_boards:summary/result/win',
    'lose': '#event_boards:summary/result/loss',
    'draw': '#event_boards:summary/result/draw',
}
# The client's texts of the hits list: 'All' of the filter's groups, the results (the battle
# results' damage, the hit markers' blocked and ricochet, the armor page's no damage), the shell
# kind as the damage log shows it and in full, the settings' title.
_ALL = '#menu:carousel_tank_filter/all'
_HIT_RESULTS = {
    'damage': '#battle_results:common/tooltip/damage/header',
    'blocked': '#ingame_gui:hitMarker/blocked',
    'ricochet': '#ingame_gui:hitMarker/ricochet',
    'no_damage': '#armor_inspector:armorValues/title/no_damage',
}
_SHELL_TEXT = '#ingame_gui:damageLog/shellType/%s'
_SHELL_NAME = '#item_types:shell/kinds/%s'
_SETTINGS = '#settings:title'
# The client's 'Show more' of a long list (the clan invitations').
_SHOW_MORE = '#clans:clanInvitesWindow/table/showMore'
# The client's texts of the armor page's overlay types: the title of its menu, a type by its id.
_OVERLAY_TITLE = '#armor_inspector:menu/header'
_OVERLAY_NAME = '#armor_inspector:menu/%s'
# The client's texts of the panel of a hit: the battle results' damage and critical damage, the
# armor tooltip's angle and penetration chance, the death camera's for the others. The death
# camera's have the unit after them: 'Distance {colorTagOpen}(m){colorTagClose}'.
_HIT_VALUES = {
    'damage': '#battle_results:common/tooltip/damage/header',
    'average_damage': '#death_cam:marker/paramName/shellDamageBasic',
    'penetration': '#death_cam:marker/paramName/shellPenetrationEffective',
    'average_penetration': '#death_cam:marker/paramName/shellPenetrationBasic',
    'distance_modifier': '#death_cam:marker/paramName/damageDistanceModifier',
    'penetration_chance': '#armor_inspector:armorValues/title/penetration',
    'armor': '#death_cam:marker/paramName/armorRelative',
    'nominal_armor': '#death_cam:marker/paramName/armorNominal',
    'armor_from_angle': '#death_cam:marker/paramName/shellArmorAngleGain',
    'angle': '#armor_inspector:tooltip/minor/angle/header',
    'ricochet_angle': '#death_cam:marker/paramName/angleRicochet',
    'three_caliber_rule': '#death_cam:marker/paramName/is3CaliberRuleApplied',
    'caliber': '#death_cam:marker/paramName/shellCaliber',
    'distance': '#death_cam:marker/paramName/shootDistance',
    'crits': '#battle_results:common/tooltip/crits/header',
    'gun': '#item_types:gun/name',
    'fire': '#ingame_gui:efficiencyRibbons/zoneFire',
    'ammo_bay_destroyed': '#death_cam:marker/paramName/deathReason/detonation',
}
_UNIT = re.compile(r'\s*\{colorTagOpen\}.*?\{colorTagClose\}')
_ARMOR_PART = '#armor_inspector:tooltip/armor/part/%s'
# The pictures of a vehicle (160 x 100) and of a nation's flag (160 x 100).
_VEHICLE_IMAGE = 'img://gui/maps/icons/vehicle/%s.png'
_FLAG_IMAGE = 'img://gui/maps/icons/flags/160x100/%s.png'
_SPG = 'SPG'
# The client's text of a reset (the colour settings' reset button), the camera's reset.
_RESET = '#settings:colorSettings/view/resetBtn'
# The client's choices of a question before a delete: delete, cancel.
_DELETE = '#messenger:messenger/contacts/view/manageGroup/deleteGroup/btnOk/Label'
_CANCEL = '#messenger:messenger/contacts/view/manageGroup/deleteGroup/btnCancel/Label'
# A maps training dummy ('ussr:R72_T150_MapsTraining_Dummy_HT_2') is named by its class only;
# the vehicle it copies ('ussr:R72_T150') has the name.
_MAPS_TRAINING_MARK = '_MapsTraining_'


def map_name(arena_type_id):
    """Return the name of the map (the client's arenaTypeID); '' when the client does not have
    it."""
    arena_type = ArenaType.g_cache.get(arena_type_id)
    return '' if arena_type is None else arena_type.name


def map_image(arena_type_id):
    """Return the small picture of the map (the client's arenaTypeID); '' when the client does
    not have it."""
    arena_type = ArenaType.g_cache.get(arena_type_id)
    return '' if arena_type is None else _MAP_IMAGE % arena_type.geometryName


def minimap_image(arena_type_id):
    """Return the picture of the map (the client's arenaTypeID) seen from above; '' when the
    client has none, as for some maps of events, or does not have the map."""
    arena_type = ArenaType.g_cache.get(arena_type_id)
    if arena_type is None:
        return ''
    for path in (_GAMEPLAY_MINIMAP_IMAGE % (arena_type.gameplayName, arena_type.geometryName),
                 _MINIMAP_IMAGE % arena_type.geometryName):
        if ResMgr.isFile(path):
            return 'img://' + path
    return ''


def map_bounding_box(arena_type_id):
    """Return ((min x, min z), (max x, max z)), in the world, of the map's picture seen from
    above (the client's arenaTypeID)."""
    bottom_left, upper_right = ArenaType.g_cache[arena_type_id].boundingBox
    return (bottom_left.x, bottom_left.y), (upper_right.x, upper_right.y)


def minimap_title():
    """Return the client's title of the minimap."""
    return i18n.makeString(_MINIMAP_TITLE)


def _original_type(type_cd):
    # The vehicle type a maps training dummy copies; the vehicle type itself for the others.
    vehicle_type = vehicles.getVehicleType(type_cd)
    if _MAPS_TRAINING_MARK not in vehicle_type.name:
        return vehicle_type
    copied = vehicle_type.name.split(_MAPS_TRAINING_MARK)[0]
    return vehicles.g_cache.vehicle(*vehicles.g_list.getIDsByName(copied))


def has_vehicle_type(type_cd):
    """Whether the client has the vehicle type (intCD)."""
    return (type_cd >> 8 & 65535) in (vehicles.g_list.getList(type_cd >> 4 & 15) or ())


def vehicle_name(type_cd):
    """Return the short name of the vehicle type (intCD); a maps training dummy's is the copied
    vehicle's."""
    return _original_type(type_cd).shortUserString


def original_type_cd(type_cd):
    """Return the vehicle type (intCD) a maps training dummy copies; the vehicle type itself for
    the others."""
    return _original_type(type_cd).compactDescr


def result_text(team_result):
    """Return the client's text of the result ('win', 'lose', 'draw'); '' when not known."""
    return '' if team_result is None else i18n.makeString(_RESULTS[team_result])


def day(timestamp):
    """Return the date of the moment (seconds since the epoch) in the client's format."""
    return backport.getShortDateFormat(timestamp)


def time_of_day(timestamp):
    """Return the time of the moment (seconds since the epoch) in the client's format."""
    return backport.getShortTimeFormat(timestamp)


def vehicle_class(type_cd):
    """Return the class tag of the vehicle type (intCD): 'lightTank', 'mediumTank', 'heavyTank',
    'AT-SPG', 'SPG'."""
    return vehicles.getVehicleClass(type_cd)


def is_spg(type_cd):
    """Whether the vehicle type (intCD) is an SPG."""
    return vehicle_class(type_cd) == _SPG


def vehicle_tier(type_cd):
    """Return the tier of the vehicle type (intCD) in Roman numerals."""
    return int2roman(vehicles.getVehicleType(type_cd).level)


def vehicle_image(type_cd):
    """Return the picture of the vehicle type (intCD); a maps training dummy's is the copied
    vehicle's."""
    return _VEHICLE_IMAGE % _original_type(type_cd).name.replace(':', '-')


def flag_image(type_cd):
    """Return the picture of the flag of the nation of the vehicle type (intCD)."""
    return _FLAG_IMAGE % vehicles.getVehicleType(type_cd).name.split(':')[0]


def hit_value_text(value):
    """Return the client's name of a value of a hit (a key of _HIT_VALUES), without its
    unit."""
    return _UNIT.sub('', i18n.makeString(_HIT_VALUES[value]))


def armor_part_text(part):
    """Return the client's name of an armor's part (VehicleArmorTags: 'hull')."""
    return i18n.makeString(_ARMOR_PART % part)


def all_text():
    """Return the client's 'All' of a filter."""
    return i18n.makeString(_ALL)


def hit_result_text(result):
    """Return the client's name of the hit's result (queries.hit_rows.RESULTS)."""
    return i18n.makeString(_HIT_RESULTS[result])


def _text_if_any(key):
    # The client has no text of some keys (the damage log of a smoke shell): makeString gives the
    # key back.
    text = i18n.makeString(key)
    return '' if text == key else text


def shell_text(shell_kind):
    """Return the shell kind (a name of SHELL_TYPES_LIST) as the damage log shows it: 'AP',
    'HE'...; '' when the client has none."""
    return _text_if_any(_SHELL_TEXT % shell_kind)


def shell_name(shell_kind):
    """Return the shell kind (a name of SHELL_TYPES_LIST) in full; '' when the client has
    none."""
    return _text_if_any(_SHELL_NAME % shell_kind)


def show_more_text(count):
    """Return 'Show More (25)', the text of the button that shows count more of a list."""
    return '%s (%d)' % (i18n.makeString(_SHOW_MORE), count)


def settings_title():
    """Return the client's title of the settings."""
    return i18n.makeString(_SETTINGS)


def overlay_title():
    """Return the client's title of the armor page's overlay types."""
    return i18n.makeString(_OVERLAY_TITLE)


def overlay_name(overlay):
    """Return the client's name of the armor page's overlay type (its id: 'no_armor',
    'nominal', 'penetration')."""
    return i18n.makeString(_OVERLAY_NAME % overlay)


def delete_choices():
    """Return the client's choices of a question before a delete: (delete, cancel)."""
    return i18n.makeString(_DELETE), i18n.makeString(_CANCEL)


def reset_text():
    """Return the client's text of a reset."""
    return i18n.makeString(_RESET)
