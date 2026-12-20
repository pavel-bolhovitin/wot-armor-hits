"""The 3D hangar while the page is open, on the stubs of the client."""
from __future__ import absolute_import, division, print_function

import pytest
from client_stubs import HangarVehicleAppearance
from fakes import HEAVY, LIGHT, MEDIUM
from sagtary_armor_hits_v2.ui.hangar.scene import HangarScene

IDLE = 'cameraRelatedEvents/forceDisableIdleParalaxMovement'
MOUSE_MOVE = 'cameraRelatedEvents/lobbyViewMouseMove'
OVER_SCENE = 'notifyCursorOver3dScene'
HANGAR_PITCH = (-1.4, -0.07)
FREE_PITCH = (-1.5, 1.5)
# The vehicle types (intCD) of the descriptors; LIGHT is a maps training dummy of 1585.
HEAVY_CD, MEDIUM_CD = 5121, 1297
OTHER_HEAVY = '0114010203'


@pytest.fixture
def scene(client):
    return HangarScene()


def preview(descriptor, type_cd):
    """What the hangar loads for the vehicle of the descriptor with its modules."""
    compact_descr = descriptor.decode('hex')
    return ('preview', type_cd, compact_descr, ('emblems', compact_descr))


def idle_turned(client):
    """isDisable of each turning of the idle flight and the parallax."""
    return [ctx['isDisable'] for event, ctx, scope in client.event_bus.handled
            if event == IDLE and ctx['setIdle'] and ctx['setParallax'] and scope == 'lobby']


def test_the_vehicle_of_a_hit_with_its_modules(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.show_vehicle(MEDIUM)
    scene.show_vehicle(HEAVY)
    assert client.hangar_space.loaded == [preview(MEDIUM, MEDIUM_CD), preview(HEAVY, HEAVY_CD)]


def test_a_maps_training_dummy_as_the_vehicle_it_copies(client, scene):
    scene.open()
    scene.show_vehicle(LIGHT)
    assert client.hangar_space.loaded == [('preview', 1585, None, ('emblems', 'default 1585'))]


def test_the_same_vehicle_type_with_other_modules_after_another_selection(client, scene):
    scene.open()
    scene.show_vehicle(HEAVY)
    scene.show_vehicle(OTHER_HEAVY)
    assert client.hangar_space.loaded == [preview(HEAVY, HEAVY_CD), 'own',
                                          preview(OTHER_HEAVY, HEAVY_CD)]


def test_no_vehicle_then_the_same_one_again(client, scene):
    scene.open()
    scene.show_vehicle(HEAVY)
    scene.show_vehicle(None)
    scene.show_vehicle(HEAVY)
    scene.show_vehicle(None)
    scene.show_vehicle(MEDIUM)
    assert client.hangar_space.loaded == [preview(HEAVY, HEAVY_CD), None, preview(HEAVY, HEAVY_CD),
                                          None, preview(MEDIUM, MEDIUM_CD)]


def test_the_own_vehicle_back_when_the_scene_closes(client, scene):
    scene.open()
    scene.close()
    scene.open()
    scene.show_vehicle(None)
    scene.close()
    scene.open()
    scene.show_vehicle(HEAVY)
    scene.close()
    assert client.hangar_space.loaded == [None, 'own', preview(HEAVY, HEAVY_CD), 'own']
    assert not client.preview_vehicle.isPresent()


def marks_on_gun():
    """The marks the client draws on a hangar vehicle's gun now."""
    return HangarVehicleAppearance()._getThisVehicleDossierInsigniaRank()


def test_no_marks_on_the_gun_of_a_vehicle_of_a_battle(client, scene):
    scene.open()
    scene.show_vehicle(HEAVY)
    scene.show_vehicle(None)
    scene.show_vehicle(HEAVY)
    scene.show_vehicle(OTHER_HEAVY)
    scene.close()
    # The marks back before the own vehicle loads.
    assert client.hangar_space.loaded[-1] == 'own'
    assert client.hangar_space.marks == [0, 0, 0, 0, 0, 3]
    assert marks_on_gun() == 3


def test_the_marks_under_another_mods_method(client, scene):
    scene.open()
    scene.show_vehicle(HEAVY)
    under = vars(HangarVehicleAppearance)['_getThisVehicleDossierInsigniaRank']

    def other_mods(appearance):
        return under(appearance) + 10

    HangarVehicleAppearance._getThisVehicleDossierInsigniaRank = other_mods
    scene.close()
    assert vars(HangarVehicleAppearance)['_getThisVehicleDossierInsigniaRank'] is other_mods
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.close()
    assert client.hangar_space.marks == [0, 13, 0, 13]


def test_the_camera_free_and_still_while_open(client, scene):
    scene.open()
    assert (client.camera_system.pitch_limits, client.camera.collisions) == (
        FREE_PITCH, [False, False])
    assert idle_turned(client) == [True]
    scene.close()
    assert (client.camera_system.pitch_limits, client.camera.collisions) == (
        HANGAR_PITCH, [True, True])
    assert client.camera_system.moves == [{'pitch': -0.4}]
    assert idle_turned(client) == [True, False]


def test_the_camera_free_again_when_the_client_sets_it_up(client, scene):
    scene.open()
    params = client.camera_system._HangarCameraSystem__mouseMoveParams
    params.pitchConstraints = (-1.3, -0.1)
    client.camera.collisions = [True, True]
    client.camera_system.onCameraSwitched('Tank')
    assert (client.camera_system.pitch_limits, client.camera.collisions) == (
        FREE_PITCH, [False, False])
    client.hangar_space.onVehicleChanged()
    scene.close()
    assert client.camera_system.pitch_limits == (-1.3, -0.1)
    assert idle_turned(client) == [True, False, True, False, True, False]


def test_the_camera_flying_between_two_cameras(client, scene):
    client.camera_system.is_switching = True
    scene.open()
    assert (client.camera_system.pitch_limits, client.camera.collisions) == (
        FREE_PITCH, [True, True])
    scene.close()
    assert (client.camera_system.pitch_limits, client.camera_system.moves) == (HANGAR_PITCH, [])


def test_the_camera_gone_with_the_hangar_space(client, scene):
    scene.open()
    client.hangar_space.onSpaceDestroy()
    scene.close()
    assert client.camera_system.pitch_limits == FREE_PITCH
    assert client.camera_system.onCameraSwitched == []
    assert client.hangar_space.onVehicleChanged == []


def test_without_a_hangar_space_only_still(client, scene):
    client.hangar_space.spaceID = None
    scene.open()
    scene.close()
    assert (client.camera_system.pitch_limits, idle_turned(client)) == (
        HANGAR_PITCH, [True, False])


def test_the_mouse_over_the_scene(client, scene):
    scene.open()
    scene.move_camera(3.0, -2.0, 0.0)
    scene.set_mouse_over(True)
    handled = [(event, ctx, scope) for event, ctx, scope in client.event_bus.handled
               if event != IDLE]
    assert handled == [(MOUSE_MOVE, {'dx': 3.0, 'dy': -2.0, 'dz': 0.0}, 'default'),
                       (OVER_SCENE, {'isOver3dScene': True}, 'default')]


def test_closed_it_changes_nothing(client, scene):
    scene.show_vehicle(HEAVY)
    scene.move_camera(3.0, -2.0, 0.0)
    scene.set_mouse_over(True)
    scene.open()
    scene.show_vehicle(HEAVY)
    scene.close()
    scene.show_vehicle(MEDIUM)
    assert client.hangar_space.loaded == [preview(HEAVY, HEAVY_CD), 'own']
    assert [event for event, _, _ in client.event_bus.handled if event != IDLE] == []
    assert idle_turned(client)[-1] is False


def test_the_vehicle_back_also_when_the_camera_fails(client, scene, caplog, monkeypatch):
    scene.open()
    scene.show_vehicle(HEAVY)
    monkeypatch.setattr(client.camera_system, 'moveCamera', lambda **kwargs: 1 / 0)
    scene.close()
    assert client.hangar_space.loaded[-1] == 'own'
    assert [record.getMessage() for record in caplog.records] == [
        'HangarScene: put the camera back failed']


def overlays(client):
    """The armor overlays put on each vehicle's game object, the own one first: showProbability
    of each one, 'off' when taken off."""
    return [game_object.overlays for game_object in client.hangar_space.game_objects]


def test_the_armor_overlay_on_the_vehicle_of_a_hit(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.set_shot(HEAVY, 'ARMOR_PIERCING', True)
    scene.show_overlay('penetration')
    scene.show_vehicle(HEAVY)
    assert overlays(client) == [[], [True, 'off'], [True]]
    assert client.shell_params == [(1546, 3)]


def test_another_overlay_after_the_old_one_has_gone(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.set_shot(HEAVY, 'HIGH_EXPLOSIVE', None)
    scene.show_overlay('nominal')
    scene.show_overlay('nominal')
    scene.show_overlay('penetration')
    assert client.hangar_space.game_object.overlays == [False, 'off']
    client.run_callbacks()
    scene.show_overlay('no_armor')
    client.run_callbacks()
    assert client.hangar_space.game_object.overlays == [False, 'off', True, 'off']
    assert client.callbacks == {}


def test_the_shot_of_a_hit(client, scene):
    scene.open()
    for shot in ((HEAVY, 'ARMOR_PIERCING', None), (HEAVY, 'ARMOR_PIERCING', True),
                 (HEAVY, 'ARMOR_PIERCING', False), (HEAVY, 'HIGH_EXPLOSIVE', False),
                 (HEAVY, 'HIGH_EXPLOSIVE', False), (MEDIUM, 'HIGH_EXPLOSIVE', False)):
        scene.set_shot(*shot)
    assert client.shell_params == [(1290, 3), (1546, 3), (1290, 3), (1034, 3), (1034, 3)]


def test_the_penetration_chance_without_a_shot_is_the_nominal_armor(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.show_overlay('penetration')
    scene.set_shot(MEDIUM, 'HOLLOW_CHARGE', None)
    client.run_callbacks()
    for shot in ((MEDIUM, 'HOLLOW_CHARGE', False), (None, 'ARMOR_PIERCING', False),
                 (MEDIUM, None, None)):
        scene.set_shot(*shot)
        client.run_callbacks()
    assert client.hangar_space.game_object.overlays == [False, 'off', True, 'off', False]
    assert client.shell_params == [(1802, 3)]


def test_no_overlay_without_a_vehicle(client, scene):
    scene.open()
    scene.show_overlay('nominal')
    scene.show_vehicle(None)
    scene.show_vehicle(MEDIUM)
    assert overlays(client) == [[False, 'off'], [False]]


def test_the_overlay_off_when_the_scene_closes(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.set_shot(HEAVY, 'ARMOR_PIERCING', False)
    scene.show_overlay('penetration')
    scene.show_overlay('nominal')
    scene.close()
    assert client.callbacks == {}
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.set_shot(HEAVY, 'ARMOR_PIERCING', False)
    assert overlays(client) == [[], [True, 'off'], [], []]
    assert client.shell_params == [(1290, 3), (1290, 3)]
    assert (client.hangar_space.onVehicleChangeStarted, client.hangar_space.onSpaceDestroy) != (
        [], [])
    scene.close()
    assert (client.hangar_space.onVehicleChangeStarted, client.hangar_space.onSpaceDestroy) == (
        [], [])


def test_the_overlay_gone_with_the_hangar_space(client, scene):
    scene.open()
    scene.show_vehicle(MEDIUM)
    scene.show_overlay('nominal')
    scene.show_overlay('no_armor')
    client.hangar_space.onSpaceDestroy()
    client.hangar_space.spaceID = None
    scene.set_shot(HEAVY, 'ARMOR_PIERCING', False)
    scene.close()
    assert (overlays(client), client.callbacks) == ([[], [False, 'off'], []], {})
    assert client.shell_params == []


def test_closed_it_shows_no_overlay(client, scene):
    scene.show_overlay('nominal')
    scene.set_shot(HEAVY, 'ARMOR_PIERCING', False)
    assert (overlays(client), client.shell_params) == ([[]], [])


def test_not_an_overlay_type(client, scene):
    scene.open()
    with pytest.raises(ValueError):
        scene.show_overlay('thickness')
