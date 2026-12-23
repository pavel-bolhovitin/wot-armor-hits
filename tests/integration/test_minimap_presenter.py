"""The minimap's presenter on the stubs of the client's caches."""
from __future__ import absolute_import, division, print_function

import pytest
from fakes import ALLY, ARENA, ENEMY, RECORDER, FakeVehicleItems
from records import battle, shot
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.queries.hit_rows import hit_rows
from sagtary_armor_hits_v2.ui.battle_atlas import BattleAtlas
from sagtary_armor_hits_v2.ui.hits_page.minimap import MinimapModel, MinimapPresenter


NO_LINE = {'side': '', 'startX': 0.0, 'startY': 0.0, 'endX': 0.0, 'endY': 0.0, 'isRay': False}


@pytest.fixture
def minimap(client):
    return MinimapPresenter(MinimapModel(), BattleAtlas())


def fields(minimap):
    values = minimap._model.fields()
    values['vehicles'] = [vehicle.fields() for vehicle in values['vehicles']]
    values['shotLine'] = values['shotLine'].fields()
    return values


def first_row(made):
    return hit_rows(made, FakeVehicleItems())[0]


def with_snapshot():
    """A battle with a hit of the enemy; the client did not see the ally."""
    made = battle(shot(161.5))
    made.add_snapshot(161.5, events.SnapshotSeen.from_dict({
        'camera_rotation_x': 0.0, 'camera_rotation_y': 0.0, 'vehicles': [{
            'battle_player_id': player_id, 'is_visible': int(yaw is not None), 'is_alive': 1,
            'position_x': 0.0, 'position_y': 0.0, 'position_z': 100.0, 'rotation_x': None,
            'rotation_y': yaw, 'rotation_z': None, 'health': None if yaw is None else 825,
            'turret_rotation_y': None if yaw is None else 0.25, 'gun_rotation_x': None,
            'shell_params_switcher': None}
            for player_id, yaw in ((RECORDER, 1.5), (ENEMY, 0.5), (ALLY, None))]}))
    return made


def test_hidden_without_a_battle(minimap):
    minimap.show(None, None)
    assert (fields(minimap)['image'], fields(minimap)['vehicles']) == ('', [])


def test_the_map_without_vehicles_when_no_hit_is_chosen(minimap):
    minimap.show(with_snapshot(), None)
    assert fields(minimap) == {
        'title': 'Minimap', 'image': 'img://gui/maps/icons/map/99_poland.png',
        'atlas': 'img://gui/flash/atlases/battleAtlas.dds', 'vehicles': [],
        'shotLine': NO_LINE, 'hitKey': ''}


def test_the_gameplays_own_map_first(minimap, client):
    client.resources.add('gui/maps/icons/map/ctf/99_poland.png')
    minimap.show(battle(), None)
    assert fields(minimap)['image'] == 'img://gui/maps/icons/map/ctf/99_poland.png'


def test_hidden_when_the_client_has_no_picture_of_the_map(minimap, client):
    client.resources.clear()
    made = with_snapshot()
    minimap.show(made, first_row(made))
    assert (fields(minimap)['image'], fields(minimap)['vehicles']) == ('', [])


def test_the_vehicles_with_their_icons(minimap):
    made = with_snapshot()
    minimap.show(made, first_row(made))
    ally, enemy, recorder = fields(minimap)['vehicles']
    assert ally == {
        'x': 0.5, 'y': 0.5, 'side': 'ally', 'name': 'T1 Cunningham',
        'iconX': 0, 'iconY': 1000, 'iconWidth': 40,
        'iconHeight': 50, 'anchorX': 19.5, 'anchorY': 25.0, 'rotation': 0.0,
        'hasGunYaw': False, 'gunYaw': 0.0, 'hasHealth': False, 'healthPart': 0.0}
    assert (enemy['side'], enemy['name'], enemy['iconX'], enemy['rotation'],
            enemy['gunYaw']) == ('enemy', 'Tiger I', 200, 0.0, 0.75)
    # The hit took 240 of the recorder's 825.
    assert (recorder['name'], recorder['healthPart'], enemy['healthPart']) == (
        '', 585 / 1650, 0.5)
    assert (recorder['side'], recorder['iconX'], recorder['anchorX'], recorder['anchorY'],
            recorder['rotation'], recorder['gunYaw']) == ('recorder', 3883, 94.5, 201.5, 1.5, 1.75)


def test_no_health_left_is_not_an_unknown_one(minimap):
    made = battle(shot(161.5, damage=825))
    made.snapshots = with_snapshot().snapshots
    minimap.show(made, first_row(made))
    ally, _, recorder = fields(minimap)['vehicles']
    assert [(vehicle['hasHealth'], vehicle['healthPart']) for vehicle in (ally, recorder)] == [
        (False, 0.0), (True, 0.0)]


def test_no_icon_of_a_vehicle_of_an_unknown_class(minimap):
    made = with_snapshot()
    made.vehicles = [vehicle for vehicle in made.vehicles if vehicle.battle_player_id != ALLY]
    minimap.show(made, first_row(made))
    ally = fields(minimap)['vehicles'][0]
    assert (ally['side'], ally['iconWidth'], ally['name']) == ('ally', 0, '')


def test_the_key_tells_another_hit(minimap):
    made = battle(shot(161.5), shot(162.5))
    keys = []
    for row in hit_rows(made, FakeVehicleItems()) + [first_row(made), None]:
        minimap.show(made, row)
        keys.append(fields(minimap)['hitKey'])
    assert keys == ['%s:0' % ARENA, '%s:1' % ARENA, '%s:0' % ARENA, '']


def test_the_line_of_the_shot(minimap):
    made = with_snapshot()
    minimap.show(made, first_row(made))
    assert fields(minimap)['shotLine'] == {
        'side': 'received', 'startX': 0.5, 'startY': 0.5, 'endX': 0.5, 'endY': 0.5,
        'isRay': False}
    minimap.show(made, None)
    assert fields(minimap)['shotLine'] == NO_LINE
