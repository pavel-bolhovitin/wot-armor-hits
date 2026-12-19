"""The client's names, pictures and texts for the ids a battle keeps, in the client's language.

The battles are of this client, so it has them all: a missing one is an error.
"""
from __future__ import absolute_import, division, print_function

import ArenaType
from gui.impl import backport
from helpers import i18n
from items import vehicles

# The map's picture, 100 x 60, by the map's folder.
_MAP_IMAGE = 'img://gui/maps/icons/map/small/%s.png'
# The client's texts of the results (the event boards' summary, without "!"); R.strings does not
# declare them.
_RESULTS = {
    'win': '#event_boards:summary/result/win',
    'lose': '#event_boards:summary/result/loss',
    'draw': '#event_boards:summary/result/draw',
}
# A maps training dummy ('ussr:R72_T150_MapsTraining_Dummy_HT_2') is named by its class only;
# the vehicle it copies ('ussr:R72_T150') has the name.
_MAPS_TRAINING_MARK = '_MapsTraining_'


def map_name(arena_type_id):
    """Return the name of the map (the client's arenaTypeID)."""
    return ArenaType.g_cache[arena_type_id].name


def map_image(arena_type_id):
    """Return the small picture of the map (the client's arenaTypeID)."""
    return _MAP_IMAGE % ArenaType.g_cache[arena_type_id].geometryName


def vehicle_name(type_cd):
    """Return the short name of the vehicle type (intCD); a maps training dummy's is the copied
    vehicle's."""
    vehicle_type = vehicles.getVehicleType(type_cd)
    if _MAPS_TRAINING_MARK in vehicle_type.name:
        copied = vehicle_type.name.split(_MAPS_TRAINING_MARK)[0]
        vehicle_type = vehicles.g_cache.vehicle(*vehicles.g_list.getIDsByName(copied))
    return vehicle_type.shortUserString


def result_text(team_result):
    """Return the client's text of the result ('win', 'lose', 'draw'); '' when not known."""
    return '' if team_result is None else i18n.makeString(_RESULTS[team_result])


def day(timestamp):
    """Return the date of the moment (seconds since the epoch) in the client's format."""
    return backport.getShortDateFormat(timestamp)


def time_of_day(timestamp):
    """Return the time of the moment (seconds since the epoch) in the client's format."""
    return backport.getShortTimeFormat(timestamp)
