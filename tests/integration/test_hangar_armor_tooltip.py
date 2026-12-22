"""The armor under the mouse on the hangar's vehicle, on the stubs of the client."""
from __future__ import absolute_import, division, print_function

import pytest
from fakes import HEAVY, MEDIUM
from sagtary_armor_hits_v2.ui.hangar.scene import HangarScene

DESTROYED = 5


@pytest.fixture
def scene(client):
    """The scene open with a vehicle and its overlay, the mouse over the scene."""
    made = HangarScene()
    made.open()
    made.show_vehicle(MEDIUM)
    made.set_shot(HEAVY, 'ARMOR_PIERCING', True)
    made.show_overlay('penetration')
    client.hangar_space.isCursorOver3DScene = True
    return made


def move_mouse(client):
    """The mouse moves: the game calls its handlers; none of them takes the event."""
    assert not [handler for handler in list(client.mouse_handlers) if handler(object())]


def enter(client):
    client.hangar_space.onMouseEnter(client.hangar_space.vehicle_entity)


def leave(client):
    client.hangar_space.onMouseExit(client.hangar_space.vehicle_entity)


def test_the_window_filled_before_it_loads(client, scene):
    move_mouse(client)
    assert client.armor_tooltips == []
    enter(client)
    window, = client.armor_tooltips
    assert window.entity is client.hangar_space.vehicle_entity
    assert [step if step == 'load' else step[0] for step in window.done] == [
        'move', 'update', 'load']
    assert window.done[0] == ('move', 640, 361)
    assert window.done[1][1:3] == ('penetration', 'shell params 1546')
    assert client.mouse.has_armor_cursor


def test_each_mouse_event_moves_and_fills_the_same_window(client, scene):
    enter(client)
    client.mouse.pixels, client.interface_scale = (901, 300), 2.0
    move_mouse(client)
    window, = client.armor_tooltips
    assert window.done[3] == ('move', 450, 150)
    assert len(window.done) == 5 and window.done[4][0] == 'update'


def test_no_window_where_the_ray_meets_no_armor(client, scene):
    client.mouse.materials = [None, None]
    enter(client)
    client.mouse.materials = []
    move_mouse(client)
    assert client.armor_tooltips == []
    client.mouse.materials = [None, 'turret']
    move_mouse(client)
    client.mouse.materials = [None]
    move_mouse(client)
    window, = client.armor_tooltips
    assert window.done[-1] == 'destroy'
    assert not client.mouse.has_armor_cursor


def test_the_window_goes_when_the_mouse_leaves_the_vehicle(client, scene):
    enter(client)
    client.hangar_space.onMouseExit(object())
    assert client.armor_tooltips[0].done[-1] == 'load'
    leave(client)
    move_mouse(client)
    window, = client.armor_tooltips
    assert window.done[-1] == 'destroy'


def test_away_from_the_scene_for_a_frame_the_window_stays(client, scene):
    client.run_callbacks()
    enter(client)
    client.hangar_space.isCursorOver3DScene = False
    client.hangar_space.onNotifyCursorOver3dScene(False)
    move_mouse(client)
    (seconds, _), = client.callbacks.values()
    assert seconds == 0.15
    client.hangar_space.isCursorOver3DScene = True
    client.hangar_space.onNotifyCursorOver3dScene(True)
    assert client.callbacks == {}
    window, = client.armor_tooltips
    assert 'destroy' not in window.done
    # Away longer: the window goes. Back again without a mouse event in time: it stays.
    client.hangar_space.isCursorOver3DScene = False
    move_mouse(client)
    client.hangar_space.isCursorOver3DScene = True
    client.run_callbacks()
    assert 'destroy' not in window.done
    client.mouse.inWindow = False
    move_mouse(client)
    client.run_callbacks()
    assert window.done[-1] == 'destroy' and not client.mouse.has_armor_cursor


def test_a_window_the_client_destroyed_is_made_again(client, scene):
    enter(client)
    first, = client.armor_tooltips
    first.onStatusChanged(3)
    assert client.mouse.has_armor_cursor
    first.onStatusChanged(DESTROYED)
    assert not client.mouse.has_armor_cursor and 'destroy' not in first.done
    move_mouse(client)
    assert len(client.armor_tooltips) == 2


def test_the_window_goes_with_its_vehicle(client, scene):
    enter(client)
    scene.show_vehicle(HEAVY)
    first, = client.armor_tooltips
    assert first.done[-1] == 'destroy'
    # The mouse is still over it: the next event shows the armor of the new vehicle.
    move_mouse(client)
    assert len(client.armor_tooltips) == 2
    client.hangar_space.isModelLoaded = False
    move_mouse(client)
    assert client.armor_tooltips[1].done[-1] == 'destroy'


def test_without_a_shot_the_nominal_armor(client, scene):
    scene.set_shot(None, None, None)
    enter(client)
    scene.show_overlay('no_armor')
    move_mouse(client)
    window, = client.armor_tooltips
    assert [step[1:3] for step in window.done if step[0] == 'update'] == [
        ('nominal', None), ('no_armor', None)]


def test_only_while_the_scene_is_open(client, scene):
    space = client.hangar_space
    assert len(space.selectable_locks) == 1
    enter(client)
    scene.close()
    assert client.armor_tooltips[0].done[-1] == 'destroy'
    assert (space.selectable_locks, client.mouse_handlers) == ([], set())
    assert (space.onMouseEnter, space.onMouseExit, space.onNotifyCursorOver3dScene) == (
        [], [], [])
    # Opened with the mouse over the vehicle already: the client does not tell it again.
    client.mouse.target = space.vehicle_entity
    scene.open()
    move_mouse(client)
    assert len(client.armor_tooltips) == 2
    # The hangar space goes before the page.
    space.space = None
    scene.close()


def test_an_error_stops_the_tooltip_until_the_next_time(client, scene, caplog, monkeypatch):
    enter(client)
    window, = client.armor_tooltips
    monkeypatch.setattr(client.mouse, 'materials', None)
    for _ in range(3):
        move_mouse(client)
    assert [record.getMessage() for record in caplog.records] == [
        'HangarArmorTooltip: show the armor failed']
    assert window.done[-1] == 'destroy' and not client.mouse.has_armor_cursor
    monkeypatch.undo()
    move_mouse(client)
    assert len(client.armor_tooltips) == 1
    scene.close()
    scene.open()
    enter(client)
    assert len(client.armor_tooltips) == 2
