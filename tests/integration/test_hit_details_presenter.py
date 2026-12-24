# -*- coding: utf-8 -*-
"""The hit details' presenter on the stubs of the client's vehicles."""
from __future__ import absolute_import, division, print_function

import sys

import pytest
from client_stubs import FixedDict
from fakes import ENEMY, HEAVY, LIGHT, MEDIUM, RECORDER, SPG, FakeVehicleItems
from records import (CRIT, FIRE, GUN, KILLED, MODULE, PIERCED, TRACK, battle, damage_info, death,
                     direction, event, explosion, point, shot, shot_result)
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.battle import Vehicle
from sagtary_armor_hits_v2.queries.hit_rows import hit_rows
from sagtary_armor_hits_v2.ui.hangar.hit_armor import ArmorLayer, HitArmor
from sagtary_armor_hits_v2.ui.hits_page.damaged_devices import damaged_devices
from sagtary_armor_hits_v2.ui.hits_page.hit_details import HitDetailsModel, HitDetailsPresenter
from sagtary_armor_hits_v2.queries.device_damage import DeviceDamage

HULL_ARMOR = HitArmor((ArmorLayer('hull', 1, 75),), 75, 79, 20, 87, False)
# The rows of the angle: the shell's of the hits here.
RICOCHET = [(u'> 70°', 'Ricochet Angle')]
CALIBER = [('85', 'Caliber')]


@pytest.fixture
def scene():
    return FixedDict(hit_armor=None)


@pytest.fixture
def details(client, scene):
    return HitDetailsPresenter(HitDetailsModel(), scene)


def plain(model):
    """The model's fields, the view models of its lists as fields too."""
    return {name: [plain(item) for item in value] if isinstance(value, list) else value
            for name, value in model.fields().items()}


def shown(details, made):
    row, = hit_rows(made, FakeVehicleItems())
    details.show(row)
    return plain(details._model)


def sections(fields):
    """{kind: (value, [(value, name) of its rows])}."""
    return {section['kind']: (section['valueText'],
                              [(row['valueText'], row['label']) for row in section['rows']])
            for section in fields['sections']}


def seen_at(made, meters):
    """Add the snapshot of the hit: the enemy meters away from the recorder."""
    made.add_snapshot(161.5, events.SnapshotSeen.from_dict({
        'camera_rotation_x': 0.0, 'camera_rotation_y': 0.0, 'vehicles': [{
            'battle_player_id': player_id, 'is_visible': 1, 'is_alive': 1, 'position_x': x,
            'position_y': 0.0, 'position_z': 0.0, 'rotation_x': 0.0, 'rotation_y': 0.0,
            'rotation_z': 0.0, 'health': 1000, 'turret_rotation_y': 0.0, 'gun_rotation_x': 0.0,
            'shell_params_switcher': None}
            for player_id, x in ((RECORDER, 0.0), (ENEMY, meters))]}))
    return made


def test_hidden_without_a_hit(details):
    shown(details, battle(shot(161.5)))
    details.show(None)
    assert not details._model.fields()['isVisible']


def test_the_hit_that_destroyed_its_target_is_a_kill(details):
    dealt = shot(161.5, target=ENEMY, attacker=RECORDER)
    assert shown(details, battle(dealt, shot_result(161.5, flags=PIERCED | KILLED)))['isKill']
    assert shown(details, battle(shot(161.5), damage_info(161.5, code=25)))['isKill']
    # Another hit after it takes the icon off.
    assert not shown(details, battle(dealt, shot_result(161.5)))['isKill']


def test_the_cards_of_the_two_vehicles(details):
    fields = shown(details, battle(shot(161.5)))
    assert (fields['isVisible'], fields['shellText'], fields['isGoldShell'],
            fields['isSpgShell']) == (True, 'AP', False, False)
    attacker, target = fields['vehicles']
    assert attacker == {
        'role': 'Shooter', 'player': 'Enemy', 'vehicleName': 'Tiger I', 'tier': 'VI',
        'image': 'img://gui/maps/icons/vehicle/germany-G04_PzVI_Tiger_I.png',
        'flag': 'img://gui/maps/icons/flags/160x100/germany.png', 'modules': [
            {'icon': 'img://gui/maps/icons/modules/gun.png', 'tier': 'VI', 'shellMode': ''},
            {'icon': 'img://gui/maps/icons/shell/x64x64/icon_1290.png', 'tier': '',
             'shellMode': ''}]}
    assert (target['role'], target['player'], target['vehicleName']) == (
        'Target', 'Recorder', 'T-34')
    assert [(module['icon'].rsplit('/')[-1], module['tier']) for module in target['modules']] == [
        ('tower.png', 'V'), ('gun.png', 'VI')]


def test_a_vehicle_without_a_turret(details):
    made = battle(shot(161.5, target=ENEMY, attacker=RECORDER))
    made.vehicles.append(Vehicle(ENEMY, 150.0, SPG, 400))
    target = shown(details, made)['vehicles'][1]
    assert [module['icon'].rsplit('/')[-1] for module in target['modules']] == ['gun.png']


def test_an_attacker_the_client_does_not_know(details):
    made = battle(shot(161.5))
    made.vehicles = [vehicle for vehicle in made.vehicles if vehicle.battle_player_id != ENEMY]
    fields = shown(details, made)
    attacker = fields['vehicles'][0]
    assert (attacker['player'], attacker['vehicleName'], attacker['modules']) == ('Enemy', '', [])
    assert sections(fields)['damage'] == ('240', [])
    assert 'penetration' not in sections(fields)


def test_the_sections_before_the_armor_is_found(details):
    fields = shown(details, battle(shot(161.5)))
    assert [section['kind'] for section in fields['sections']] == [
        'damage', 'penetration', 'armor', 'angle', 'distance', 'crits']
    assert sections(fields) == {
        'damage': ('240', [('240', 'Average Damage')]), 'penetration': ('200', []),
        'armor': (u'—', []), 'angle': (u'—', RICOCHET + CALIBER), 'distance': (u'—', []),
        'crits': (u'—', [])}


def test_the_sections_with_the_armor_and_the_distance(details, scene):
    shown(details, seen_at(battle(shot(161.5)), 300.0))
    scene.hit_armor = HULL_ARMOR
    details.update()
    fields = plain(details._model)
    assert sections(fields) == {
        'damage': ('240', [('240', 'Average Damage')]),
        'penetration': ('180', [('200', 'Average Penetration'), ('-20', 'Distance Modifier'),
                                ('87%', 'Penetration chance')]),
        'armor': ('79', [('75', 'Nominal Armor (Hull)'), ('+4', 'Armor Gain by Slope')]),
        'angle': (u'20°', RICOCHET + CALIBER),
        'distance': ('300', []), 'crits': (u'—', [])}
    assert [section['title'] for section in fields['sections']] == [
        'Damage', 'Penetration', 'Armor', 'Hit angle', 'Distance', 'Critical damage']
    assert [section['isCounted'] for section in fields['sections']] == [
        False, True, True, True, False, False]


def test_the_armor_of_more_layers(details, scene):
    scene.hit_armor = HitArmor((ArmorLayer('chassis', 2, 40), ArmorLayer('hull', 1, 75)),
                               115, 130, 20, None, False)
    fields = sections(shown(details, battle(shot(161.5))))
    assert fields['armor'][1][0] == ('115', 'Nominal Armor (40 Chassis x2 + 75 Hull)')
    assert fields['penetration'] == ('200', [])


def test_no_ricochet_by_the_three_caliber_rule(details, scene):
    scene.hit_armor = HitArmor((ArmorLayer('hull', 1, 20),), 20, 60, 71, 100, True)
    fields = shown(details, battle(shot(161.5)))
    assert sections(fields)['angle'] == (
        u'71°', [('', 'No ricochet (3-Caliber Rule)')] + CALIBER)


def test_a_high_explosive_shell(details, scene):
    scene.hit_armor = HULL_ARMOR
    made = seen_at(battle(shot(161.5, points=(point(shell_type=1),))), 300.0)
    fields = sections(shown(details, made))
    assert fields['penetration'] == ('200', [('87%', 'Penetration chance')])
    assert fields['angle'] == (u'20°', [('152', 'Caliber')])
    scene.hit_armor = None
    assert sections(shown(details, battle(explosion(161.5))))['armor'] == (u'—', [])


def dealt_crits(details, flags, *records):
    """(value, [(icon, name, number) of its rows], whether it is marked) of the critical damage of
    a hit by the recorder."""
    fields = shown(details, battle(shot(161.5, target=ENEMY, attacker=RECORDER),
                                   shot_result(161.5, flags=PIERCED | flags), *records))
    assert (fields['devices'], fields['tankParts']) == ([], [])
    crits = fields['sections'][-1]
    assert [row['valueText'] for row in crits['rows']] == [''] * len(crits['rows'])
    rows = [(row['icon'].rsplit('/')[-1], row['label'], row['count']) for row in crits['rows']]
    return crits['valueText'], rows, crits['isMarked']


def test_the_critical_damage_of_a_hit_by_the_recorder(details):
    assert dealt_crits(details, 0) == ('0', [], False)
    assert dealt_crits(details, TRACK | GUN, event(162.0, CRIT, value=2)) == (
        '2', [('chassis_white.png', 'Track(s)', 0), ('gun_white.png', 'Gun', 0)], True)
    assert dealt_crits(details, TRACK | FIRE, event(162.0, CRIT, value=3)) == (
        '3', [('chassis_white.png', 'Track(s)', 0), ('fire.png', 'Fire', 0),
              ('', 'Module or crew', 2)], True)


def test_the_critical_damage_without_its_number(details):
    assert dealt_crits(details, TRACK) == (
        u'—', [('chassis_white.png', 'Track(s)', 0)], True)
    assert dealt_crits(details, MODULE) == (
        u'—', [('', 'Module or crew', 0)], True)


def test_a_fire_without_critical_damage(details):
    assert dealt_crits(details, FIRE) == ('0', [('fire.png', 'Fire', 0)], True)


def test_an_exploded_ammo_rack(details):
    assert dealt_crits(details, KILLED | MODULE, death(161.6, -13),
                       event(162.0, CRIT, value=2)) == (
        '2', [('ammoBay_red.png', 'Ammo Rack Exploded!', 0), ('', 'Module or crew', 1)], True)


def test_the_wheels_of_a_wheeled_target(details, monkeypatch):
    make = sys.modules['items.vehicles'].VehicleDescr
    wheeled = make(compactDescr=MEDIUM.decode('hex')).type
    wheeled.isWheeledVehicle = True
    vehicle_with(monkeypatch, type=wheeled)
    assert dealt_crits(details, TRACK)[1] == [('wheel_white.png', 'Wheel(s)', 0)]


def test_the_damaged_devices(details):
    # The mask: a track, the gun destroyed, a loader; the info: the left track destroyed.
    made = battle(shot(161.5), direction(161.5, crits=1 << 4 | 1 << 17 | 1 << 28),
                  damage_info(161.5, code=4, extra_index=1))
    fields = shown(details, made)
    crits = fields['sections'][-1]
    assert (crits['valueText'], crits['isMarked']) == ('3', True)
    icons = [(device['group'], device['icon'].rsplit('/')[-1], device['state'])
             for device in fields['devices']]
    assert icons == [
        ('left', 'engine.png', 'normal'), ('left', 'ammoBay.png', 'normal'),
        ('left', 'gun_red.png', 'destroyed'), ('left', 'turretRotator.png', 'normal'),
        ('right', 'chassis_red.png', 'destroyed'), ('right', 'surveyingDevice.png', 'normal'),
        ('right', 'radio.png', 'normal'), ('right', 'fuelTank.png', 'normal'),
        ('crew', 'commander.png', 'normal'), ('crew', 'gunner.png', 'normal'),
        ('crew', 'driver.png', 'normal'), ('crew', 'loader_orange.png', 'critical'),
        ('crew', 'loader_orange.png', 'critical')]
    assert [(part['name'], part['state']) for part in fields['tankParts']] == [
        ('trackLeft', 'destroyed'), ('trackRight', 'normal')]


def test_the_loader_told_apart(client):
    cells, _ = damaged_devices(HEAVY, DeviceDamage((('loader', 'critical'),),
                                                   (('loader2', 'critical'),)))
    assert [cell.fields()['state'] for cell in cells][-2:] == ['normal', 'critical']


def vehicle_with(monkeypatch, **fields):
    """The client's vehicle descriptor with other fields."""
    vehicles = sys.modules['items.vehicles']
    make = vehicles.VehicleDescr

    def made(compactDescr):
        descriptor = make(compactDescr)
        for name, value in fields.items():
            setattr(descriptor, name, value)
        return descriptor
    monkeypatch.setattr(vehicles, 'VehicleDescr', made)


def test_a_track_within_a_track(client, monkeypatch):
    vehicle_with(monkeypatch, isTrackWithinTrack=True)
    _, parts = damaged_devices(HEAVY, DeviceDamage((('chassis', 'critical'),),
                                                   (('rightTrack1', 'critical'),)))
    assert [(part.fields()['name'], part.fields()['state']) for part in parts] == [
        ('trackLeftMain', 'normal'), ('trackLeftReserve', 'normal'),
        ('trackRightReserve', 'normal'), ('trackRightMain', 'critical')]


def test_the_wheels_from_the_front(client, monkeypatch):
    wheeled = FixedDict(isWheeledVehicle=True, crewRoles=(('commander',),))
    chassis = FixedDict(generalWheelsAnimatorConfig=FixedDict(getNonTrackWheelsCount=lambda: 4))
    vehicle_with(monkeypatch, type=wheeled, chassis=chassis)
    cells, parts = damaged_devices(HEAVY, DeviceDamage((('chassis', 'critical'),),
                                                       (('wheel3', 'critical'),)))
    assert cells[4].fields()['icon'].endswith('/wheel_orange.png')
    assert [(part.fields()['name'], part.fields()['row'], part.fields()['state'])
            for part in parts] == [
        ('wheelLeft', 0, 'normal'), ('wheelRight', 0, 'critical'),
        ('wheelLeft', 1, 'normal'), ('wheelRight', 1, 'normal')]


def test_the_tooltips_of_the_modules(details):
    shown(details, battle(shot(161.5)))
    assert details.tooltip(0, 1) == {
        'isSpecial': True, 'specialAlias': 'shell',
        'specialArgs': (1290, MEDIUM.decode('hex'))}
    assert details.tooltip(1, 0) == {
        'isSpecial': True, 'specialAlias': 'module', 'specialArgs': (501, HEAVY.decode('hex'))}


def test_no_tooltip_of_a_maps_training_dummy(details):
    made = battle(shot(161.5))
    made.vehicles.append(Vehicle(ENEMY, 150.0, LIGHT, 400))
    shown(details, made)
    assert details.tooltip(0, 0) is None
