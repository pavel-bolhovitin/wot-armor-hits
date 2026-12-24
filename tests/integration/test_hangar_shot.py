"""The chosen hit on the hangar's vehicle: its way, the shell's model or the sight, the camera's
view, on the stubs of the client."""
from __future__ import absolute_import, division, print_function

import math

import pytest
from client_stubs import FixedDict, Vector3
from fakes import HEAVY, MEDIUM
from sagtary_armor_hits_v2.queries.hit_scene import Burst, HitScene, ScenePoint
from sagtary_armor_hits_v2.ui.hangar.hit_armor import hit_armor
from sagtary_armor_hits_v2.ui.hangar.scene import HangarScene

WHITE, RED, BLACK, STEEL = 0xFFFFFFFF, 0xFFC8282D, 0xFF1E1E1E, 0xFF8A8F94
ORANGE = 0xFFD2641E
# A point on the hull, the shell flying along z; the hull's node is at the origin.
HULL_POINT = ScenePoint(1, (0.0, 1.0, -1.0), (0.0, 1.0, -0.8), 3)
FIRST = Vector3(0.0, 1.0, -0.9)


def hit(*points, **fields):
    """The scene of a hit of the points, its target's turret and gun as the hangar has them."""
    values = dict(points=points, caliber=75.0, turret_yaw=0.0, gun_pitch=0.0, burst=None)
    values.update(fields)
    return HitScene(**values)


@pytest.fixture
def scene(client):
    made = HangarScene()
    made.open()
    made.show_vehicle(HEAVY)
    return made


def frame(client):
    """The engine draws a frame: the shapes drawn in it."""
    del client.drawn[:]
    client.run_callbacks()
    return list(client.drawn)


def cylinders(shapes, colour=None, radius=None):
    return [shape for shape in shapes if shape.kind == 'cylinder'
            and colour in (None, shape.set['colour'])
            and (radius is None or abs(shape.set['radius'] - radius) < 1e-9)]


def cones(shapes):
    """The cones: (the middle of the base, the tip, the base's radius, the colour); a cone's
    own tip is at its origin, its base at z = 1."""
    found = []
    for shape in shapes:
        if shape.kind == 'cone':
            matrix = shape.set['transform']
            base = matrix.applyPoint((0.0, 0.0, 1.0))
            side = matrix.applyPoint((0.5, 0.0, 1.0))
            found.append((base, matrix.translation, (side - base).length,
                          shape.set['colour']))
    return found


def close(first, second):
    return all(abs(a - b) < 1e-6 for a, b in zip(first, second))


def flights(client):
    return [move for move in client.camera_system.moves if 'targetPos' in move]


def test_the_way_and_the_shells_model_before_it(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    shapes = frame(client)
    lead = cylinders(shapes, WHITE, 0.009)[0].set['endPoints']
    assert close(lead[0], (0.0, 1.0, -3.4)) and close(lead[1], FIRST)
    assert all(shape.set['zTest'] for shape in shapes)
    # The red band, 100 mm wide (the smallest), its tip 8 cm before the way.
    band, = cylinders(shapes, RED)
    assert close(band.set['endPoints'][0], (0.0, 1.0, -3.873 + 0.19))
    assert abs(band.set['radius'] - 0.047) < 1e-9
    (base, tip, radius, _), = cones(shapes)
    assert close(base, (0.0, 1.0, -3.873 + 0.26)) and close(tip, (0.0, 1.0, -3.48))
    assert abs(radius - 0.046) < 1e-9


def test_a_composite_rigid_shells_cones_in_one_another(client, scene):
    scene.show_shot(hit(HULL_POINT, caliber=200.0), 'ARMOR_PIERCING_CR')
    drawn = cones(frame(client))
    assert [colour for _, _, _, colour in drawn] == [STEEL, BLACK, STEEL]
    # Each one starts nearer to the tip and ends farther: the one before is inside it.
    for before, after in zip(drawn, drawn[1:]):
        assert before[0].z < after[0].z < before[1].z < after[1].z
        share = (before[1].z - after[0].z) / (before[1].z - before[0].z)
        assert before[2] * share < after[2]
    assert close(drawn[-1][1], (0.0, 1.0, -3.48))


def test_a_heat_shells_round_nose(client, scene):
    scene.show_shot(hit(HULL_POINT, caliber=100.0), 'HOLLOW_CHARGE')
    nose, = [shape.set['transform'] for shape in frame(client) if 'transform' in shape.set]
    middle = -3.48 - 0.391 + 0.315
    assert close(nose.applyPoint((0.0, 0.0, 0.5)), (0.0, 1.0, middle + 0.05))
    assert close(nose.applyPoint((0.5, 0.0, 0.0)), (0.043, 1.0, middle))


def test_the_camera_looks_at_the_way_from_aside(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    frame(client)
    flight, = flights(client)
    assert close(flight['targetPos'], FIRST)
    assert (flight['yaw'], flight['pitch'], flight['distance'], flight['duration']) == (
        pytest.approx(0.6), pytest.approx(-0.35), 6.0, 0.5)


def test_the_shooter_view_shows_the_sight(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    scene.set_shooter_view(True)
    assert scene.is_shooter_view
    assert flights(client)[-1]['yaw'] == pytest.approx(0.0)
    assert flights(client)[-1]['pitch'] == pytest.approx(0.0)
    shapes = frame(client)
    assert cylinders(shapes, RED) == []
    # The circle and its four short lines, the dot in its middle, at the way's start.
    assert len(cylinders(shapes, WHITE, 0.005)) == 44
    dot, = [shape for shape in shapes if shape.kind == 'sphere']
    assert close(dot.set['position'], (0.0, 1.0, -3.4))
    # The mouse turns the camera: the sight stays.
    scene.move_camera(30.0, 0.0, 0.0)
    assert cylinders(frame(client), RED) == []
    scene.set_shooter_view(False)
    assert len(cylinders(frame(client), RED)) == 1


def test_the_reset_flies_to_the_view_again(client, scene):
    scene.reset_camera()
    assert client.camera_system.moves == []
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    scene.reset_camera()
    assert flights(client)[0] == flights(client)[1]
    scene.show_shot(None, None)
    scene.reset_camera()
    assert client.camera_system.moves[-1] == {'reset': 0.5}


def test_the_turret_and_the_gun_as_the_target_had_them(client, scene):
    turret_point = ScenePoint(2, (0.0, 0.0, 1.0), (0.0, 0.0, 1.2), 3)
    scene.show_shot(hit(turret_point, turret_yaw=0.5, gun_pitch=-0.1), 'ARMOR_PIERCING')
    appearance = client.hangar_space.vehicle_entity.appearance
    assert (appearance.turret_yaw, appearance.gun_pitch) == (0.5, -0.1)
    lead = cylinders(frame(client), WHITE, 0.009)[0].set['endPoints']
    assert close(lead[1], (math.sin(0.5) * 1.1, 2.0, math.cos(0.5) * 1.1))
    scene.show_shot(hit(turret_point, turret_yaw=None, gun_pitch=None), 'ARMOR_PIERCING')
    assert (appearance.turret_yaw, appearance.gun_pitch) == (0.0, 0.0)


def test_the_way_on_after_a_ricochet_dashed(client, scene):
    ricochet = ScenePoint(1, (0.0, 1.0, -1.0), (0.0, 1.0, -0.8), 1)
    behind = ScenePoint(1, (0.0, 1.0, 0.1), (0.0, 1.0, 0.3), 2)
    collisions = client.hangar_space.vehicle_entity.appearance.collisions
    collisions.is_loaded = False
    scene.show_shot(hit(ricochet, behind), 'ARMOR_PIERCING')
    shapes = frame(client)
    # The lead, then dashes of 10 cm and gaps to the next point, 1.1 m away.
    link = cylinders(shapes, WHITE, 0.009)[1:]
    assert len(link) == 6
    assert close(link[0].set['endPoints'][0], FIRST)
    # The collision model came: the way out of the last ricochet, mirrored by the armor.
    collisions.is_loaded = True
    out = cylinders(frame(client), WHITE, 0.009)[7:]
    assert len(out) == 8
    assert out[0].set['endPoints'][1][1] > 1.0


def test_a_high_explosive_shell_only_to_its_first_point(client, scene):
    behind = ScenePoint(1, (0.0, 1.0, 0.1), (0.0, 1.0, 0.3), 2)
    scene.show_shot(hit(HULL_POINT._replace(hit_effect_code=0), behind), 'HIGH_EXPLOSIVE')
    shapes = frame(client)
    assert len(cylinders(shapes, WHITE, 0.009)) == 1
    assert cylinders(shapes, BLACK)


def burst_ball(client):
    ball, = [shape for shape in frame(client) if shape.kind == 'sphere']
    return ball.set['position']


def test_a_burst_near_the_vehicle(client, scene):
    # It burst 1 m over the target's tracks, a slope there: here it is on the hangar's ground.
    burst = Burst((11.0, 1.0, 20.0), (10.0, 0.0, 20.0), (0.0, 0.0, 0.0))
    client.ground_height = -0.3
    scene.show_shot(hit(burst=burst, caliber=200.0), 'HIGH_EXPLOSIVE')
    shapes = frame(client)
    middle = Vector3(1.0, -0.18, 0.0)
    ball, = [shape for shape in shapes if shape.kind == 'sphere']
    assert close(ball.set['position'], middle) and close(ball.set['scale'], [0.15] * 3)
    assert set(client.ground_searches) == {(client.hangar_space.spaceID, 128)}
    # The ring and the rays, none of them under the ground.
    lines = [shape.set['endPoints'] for shape in cylinders(shapes, WHITE, 0.009)]
    ring, rays = lines[:40], lines[40:]
    assert all(abs((start - middle).length - 0.42) < 1e-6 for start, _ in ring)
    assert [round((end - middle).length, 6) for _, end in rays] == [0.8, 0.62] * 6
    assert all(end.y > start.y > -0.3 for start, end in rays)
    # The shell upright close over it, its black tip down.
    tip, = cylinders(shapes, BLACK)
    assert close(tip.set['endPoints'][1], (1.0, -0.03, 0.0))
    band, = cylinders(shapes, ORANGE)
    assert band.set['endPoints'][0].y > band.set['endPoints'][1].y > -0.03
    assert abs(band.set['radius'] - 0.49 * 0.2) < 1e-9
    flight, = flights(client)
    assert flight['yaw'] == pytest.approx(-math.pi / 2 + 0.6)
    assert flight['pitch'] == pytest.approx(-0.35)


def test_a_burst_without_the_hangars_ground(client, scene):
    burst = Burst((11.0, 1.0, 20.0), (10.0, 0.0, 20.0), (0.0, 0.0, 0.0))
    client.ground_height = None
    scene.show_shot(hit(burst=burst), 'HIGH_EXPLOSIVE')
    assert close(burst_ball(client), (1.0, 0.12, 0.0))


def test_a_burst_under_the_vehicle(client, scene):
    burst = Burst((10.0, 0.4, 20.0), (10.0, 0.0, 20.0), (0.0, 0.0, 0.0))
    scene.show_shot(hit(burst=burst), 'HIGH_EXPLOSIVE')
    assert close(burst_ball(client), (0.0, 0.12, 0.0))
    # The camera looks from its side, not from under it.
    assert flights(client)[0]['pitch'] == pytest.approx(-0.35)


def test_no_shooter_view_of_a_burst(client, scene):
    burst = Burst((11.0, 1.0, 20.0), (10.0, 0.0, 20.0), (0.0, 0.0, 0.0))
    scene.show_shot(hit(burst=burst), 'HIGH_EXPLOSIVE')
    frame(client)
    scene.set_shooter_view(True)
    assert cylinders(frame(client), ORANGE)
    assert flights(client)[0] == flights(client)[-1]
    # The toggle stays on for the next hit with a way.
    assert scene.is_shooter_view
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    assert cylinders(frame(client), RED) == []


def test_a_caliber_not_known_is_a_middle_one(client, scene):
    scene.show_shot(hit(HULL_POINT, caliber=None), 'ARMOR_PIERCING')
    band, = cylinders(frame(client), RED)
    assert abs(band.set['radius'] - 0.47 * 0.17) < 1e-9


def test_a_hit_on_a_wheel_along_the_chassis(client, scene):
    collisions = client.hangar_space.vehicle_entity.appearance.collisions
    collisions.is_loaded = False
    scene.show_shot(hit(HULL_POINT._replace(part_index=-2)), 'ARMOR_PIERCING_CR')
    assert frame(client) == []
    collisions.is_loaded = True
    lead = cylinders(frame(client), WHITE, 0.009)[0].set['endPoints']
    assert close(lead[0], (1.0, 1.0, -1.4)) and close(lead[1], (1.0, 1.0, 1.1))
    assert close(flights(client)[-1]['targetPos'], (1.0, 1.0, 1.1))
    # A ricochet off it: the way out is not known.
    scene.show_shot(hit(HULL_POINT._replace(part_index=-2, hit_effect_code=1)), 'ARMOR_PIERCING')
    assert len(cylinders(frame(client), WHITE, 0.009)) == 1


def test_a_hit_on_the_second_pair_of_tracks(client, scene):
    scene.show_shot(hit(HULL_POINT._replace(part_index=4)), 'ARMOR_PIERCING')
    assert close(cylinders(frame(client), WHITE, 0.009)[0].set['endPoints'][1], FIRST)
    # The vehicle has two pairs only.
    scene.show_shot(hit(HULL_POINT._replace(part_index=5)), 'ARMOR_PIERCING')
    assert frame(client) == []


def test_a_hit_without_a_way(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    scene.show_shot(hit(), 'ARMOR_PIERCING')
    assert frame(client) == []
    assert client.camera_system.moves[-1] == {'reset': 0.5}


def test_drawn_when_the_hangar_shows_the_hits_vehicle(client, scene):
    scene.show_vehicle(None)
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    assert frame(client) == []
    scene.show_vehicle(MEDIUM)
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    assert frame(client)
    # The hangar starts to change the vehicle: the way goes until it has loaded the hit's one.
    client.hangar_space.onVehicleChangeStarted()
    assert frame(client) == []
    client.hangar_space.onVehicleChanged()
    assert frame(client)


def test_the_same_hit_again_changes_nothing(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    assert len(flights(client)) == 1


def test_closed_the_way_goes_and_the_camera_comes_back(client, scene):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    scene.set_shooter_view(True)
    frame(client)
    scene.close()
    assert client.callbacks == {}
    assert {'reset': 0} in client.camera_system.moves
    assert client.hangar_space.onVehicleChangeStarted == []
    # The shooter view stays for the next time.
    scene.open()
    assert scene.is_shooter_view
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    scene.close()
    scene.set_shooter_view(False)
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    assert scene.is_shooter_view and client.callbacks == {}


def test_a_drawing_error_stops_the_drawing(client, scene, caplog, monkeypatch):
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    appearance = client.hangar_space.vehicle_entity.appearance
    monkeypatch.setattr(appearance.compoundModel, 'node', lambda name: 1 / 0)
    frame(client)
    assert client.callbacks == {}
    assert [record.getMessage() for record in caplog.records] == [
        'SceneShapes: draw the frame failed']


def test_the_armor_the_shell_met(client, scene):
    found = []
    scene.follow_hit_armor(lambda: found.append(scene.hit_armor))
    scene.set_shot(MEDIUM, 'ARMOR_PIERCING', False)
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    client.hangar_space.vehicle_entity.appearance.collisions.is_loaded = False
    for _ in range(3):
        frame(client)
    assert (scene.hit_armor, found) == (None, [])
    client.hangar_space.vehicle_entity.appearance.collisions.is_loaded = True
    frame(client)
    frame(client)
    assert found == [((('hull', 1, 75),), 75, 79, 20, 87, False)]
    # The same hit chosen again keeps it, another one does not.
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    assert scene.hit_armor is not None
    scene.show_shot(hit(HULL_POINT), 'HOLLOW_CHARGE')
    assert scene.hit_armor is None


def test_the_armor_from_the_point_of_the_hit(client, scene):
    collisions = client.hangar_space.vehicle_entity.appearance.collisions
    # A gun far before the hull is not what the shell hit; the hull's plate behind it is.
    collisions.met = [(0.5, 1.0, 'track', 0), (2.4, 1.0, 'track', 0), (2.6, 1.0, 'hull', 1)]
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    frame(client)
    frame(client)
    assert scene.hit_armor == ((('chassis', 1, 20), ('hull', 1, 75)), 95, 104, 30, None, False)


def test_no_armor_where_the_shell_met_none(client, scene):
    collisions = client.hangar_space.vehicle_entity.appearance.collisions
    scene.show_shot(hit(HULL_POINT), 'ARMOR_PIERCING')
    for met in ([], [(4.0, 1.0, 'hull', 1)]):
        collisions.met = met
        frame(client)
        frame(client)
        assert scene.hit_armor is None
    client.hangar_space.vehicle_entity.appearance.collisions = None
    frame(client)
    assert scene.hit_armor is None


def test_a_modern_high_explosive_shell_at_a_spaced_armor(client):
    entity = client.hangar_space.vehicle_entity
    entity.appearance.collisions.met = [(2.5, 1.0, 'track', 0), (2.6, 1.0, 'hull', 1)]
    armor = hit_armor(entity, FIRST, Vector3(0.0, 0.0, 1.0), FixedDict(
        useHEShell=True, shellCheckCaliberForRicochet=False))
    assert (armor.nominal, armor.effective, armor.chance) == (135, 154, 87)


@pytest.mark.parametrize('met, caliber, is_overmatch', [
    (('roof',), 85.0, True), (('roof',), 60.0, False), (('roof',), 60.1, True),
    # Spaced armor alone tells nothing of the armor behind it, which the shell can ricochet off.
    (('track', 'hull'), 85.0, False), (('nothing', 'track', 'hull'), 230.0, True),
    # The armor behind the first one that is not spaced is not reached.
    (('roof', 'hull'), 85.0, True)])
def test_the_three_caliber_rule(client, met, caliber, is_overmatch):
    entity = client.hangar_space.vehicle_entity
    entity.appearance.collisions.met = [(2.5 + 0.1 * index, 1.0, kind, 1)
                                        for index, kind in enumerate(met)]
    shell_params = FixedDict(useHEShell=False, shellCheckCaliberForRicochet=True,
                             shellCaliber=caliber)
    armor = hit_armor(entity, FIRST, Vector3(0.0, 0.0, 1.0), shell_params)
    assert armor.is_overmatch is is_overmatch


def test_no_three_caliber_rule_where_nothing_ricochets(client, monkeypatch):
    entity = client.hangar_space.vehicle_entity
    shell_params = FixedDict(useHEShell=False, shellCheckCaliberForRicochet=True,
                             shellCaliber=500.0)
    material = FixedDict(kind='hull', armor=75.0, mayRicochet=False,
                         checkCaliberForRicochet=True, vehicleDamageFactor=1.0)
    monkeypatch.setattr('sagtary_armor_hits_v2.ui.hangar.hit_armor.getMatinfo',
                        lambda *args: material)
    line = (FIRST, Vector3(0.0, 0.0, 1.0), shell_params)
    assert hit_armor(entity, *line).is_overmatch is False
    material.mayRicochet = True
    assert hit_armor(entity, *line).is_overmatch is True
    material.checkCaliberForRicochet = False
    assert hit_armor(entity, *line).is_overmatch is False
