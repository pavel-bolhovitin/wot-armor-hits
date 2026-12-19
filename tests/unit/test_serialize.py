# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, print_function

import json

import pytest
from client_stubs import Array, FixedDict, Rotation, Vector3
from sagtary_armor_hits_v2.game.serialize import to_json, to_rounded, to_time


class Unknown(object):
    def __repr__(self):
        return '<unknown>'


@pytest.mark.parametrize('value, expected', [
    (None, None), (True, True), (2 ** 63, 2 ** 63), (0.5, 0.5),
    ('Враг', u'Враг'), ('\xff\x01', {'hex': 'ff01'}),
    (Vector3(1, 2, 3), [1, 2, 3]),
    (Rotation(1, 2, 3), {'pitch': 1, 'yaw': 2, 'roll': 3}),
    (Array(FixedDict(networkID=1), (2, 3)), [{'networkID': 1}, [2, 3]]),
    ({'a': frozenset([1])}, {'a': [1]}),
    (Unknown(), {'repr': '<unknown>'}),
])
def test_to_json(value, expected):
    assert to_json(value) == expected


@pytest.mark.parametrize('seconds, text', [
    (60030.45592821307, '60030.456'), (1797452765.6962454, '1797452765.696'), (900, '900.0'),
    (0.00049, '0.0'), (4.589981902935866e-72, '0.0'), (-5.6e-09, '0.0'), (-1.0, '-1.0'),
])
def test_to_time(seconds, text):
    assert json.dumps(to_time(seconds)) == text


@pytest.mark.parametrize('value, places, text', [
    (97.82526397705078, 4, '97.8253'), (83.80000000000001, 1, '83.8'), (950, 2, '950.0'),
    (-7.166978548411862e-07, 5, '0.0'),
    (Vector3(240.0, 0, -0.00921333), 5, '[240.0, 0.0, -0.00921]'),
    ([0.0, 0.36815538909255386, 0.0], 4, '[0.0, 0.3682, 0.0]'),
])
def test_to_rounded(value, places, text):
    assert json.dumps(to_rounded(value, places)) == text
