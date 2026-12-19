from __future__ import absolute_import, division, print_function

import json

import pytest
from sagtary_armor_hits_v2.models.hits import (
    EXPLOSION, SHOT, ExplosionHit, HitPoint, Hits, ShotHit)

POINT = HitPoint(1, None, 0.1, 1.2, 2.3, 0.1, 1.1, 2.1, 4, 4, 0, 100.0)


def shot(server_time, *points):
    return ShotHit(SHOT, server_time, 7, 12, points, 3, 0, 240, 1, 0, 950.0, 0)


def explosion(server_time):
    return ExplosionHit(EXPLOSION, server_time, 7, 12, 101.9, 8.0, -31.5, 5, 60, 1, 0)


def hits_of(*hits):
    table = Hits()
    for hit in hits:
        table.append(hit)
    return table


def test_hits_are_read_as_they_were_added():
    added = [shot(301.5, POINT, None), explosion(302.0), shot(303.0), shot(304.0, POINT)]
    hits = hits_of(*added)
    assert list(hits) == added
    assert hits[-1] == added[-1]
    with pytest.raises(IndexError):
        hits[4]


def test_the_json_data_are_columns():
    data = hits_of(shot(301.5, POINT, None), explosion(302.0), shot(303.0, POINT)).to_dict()
    assert data['kind'] == [SHOT, EXPLOSION, SHOT]
    assert data['center_x'] == [None, 101.9, None]
    assert data['shell_velocity'] == [950.0, None, 950.0]
    assert data['hit_points']['hit_index'] == [0, 0, 2]
    assert data['hit_points']['start_y'] == [1.2, None, 1.2]
    again = Hits.from_dict(json.loads(json.dumps(data)))
    assert again.to_dict() == data


def test_a_field_of_the_other_kind_is_a_value_error():
    data = hits_of(shot(301.5, POINT)).to_dict()
    data['center_x'] = [101.9]
    with pytest.raises(ValueError):
        Hits.from_dict(data)


def test_points_of_no_shot_are_a_value_error():
    data = hits_of(explosion(302.0)).to_dict()
    data['hit_points'] = hits_of(shot(301.5, POINT)).to_dict()['hit_points']
    with pytest.raises(ValueError):
        Hits.from_dict(data)


def test_an_unknown_column_is_a_type_error():
    data = hits_of(shot(301.5, POINT)).to_dict()
    data['hit_points']['start'] = [[0.1, 1.2, 2.3]]
    with pytest.raises(TypeError):
        Hits.from_dict(data)
