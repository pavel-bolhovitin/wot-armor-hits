from __future__ import absolute_import, division, print_function

import json
from collections import namedtuple

import pytest
from sagtary_armor_hits_v2.models.columns import Table
from sagtary_armor_hits_v2.models.record import Record


class Row(Record, namedtuple('Row', ('time', 'mask', 'flag', 'name'))):
    __slots__ = ()
    TYPES = {'time': 'd', 'mask': 'I', 'flag': 'b'}


def table_of(*rows):
    table = Table(Row)
    table.extend(rows)
    return table


def test_a_table_is_read_like_a_list():
    table = table_of(Row(1.5, 2 ** 32 - 2, 1, u'a'), Row(2.0, 0, 0, None))
    assert len(table) == 2
    assert list(table) == [(1.5, 2 ** 32 - 2, 1, u'a'), (2.0, 0, 0, None)]
    assert table[-1] == table[1]
    assert [row.name for row in reversed(table)] == [None, u'a']


@pytest.mark.parametrize('index', [2, -3])
def test_a_row_out_of_range_is_an_index_error(index):
    table = table_of(Row(1.5, 0, 1, u'a'), Row(2.0, 0, 0, u'b'))
    with pytest.raises(IndexError):
        table[index]


def test_a_row_is_changed_in_its_place():
    table = table_of(Row(1.5, 0, 1, None), Row(2.0, 0, 0, u'b'))
    table[0] = table[0]._replace(name=u'a', mask=None)
    assert list(table) == [(1.5, None, 1, u'a'), (2.0, 0, 0, u'b')]


def test_none_is_null_in_every_column():
    table = table_of(Row(None, None, None, None))
    data = table.to_dict()
    assert list(data) == ['time', 'mask', 'flag', 'name']
    assert data == {'time': [None], 'mask': [None], 'flag': [None], 'name': [None]}
    assert list(Table.from_dict(Row, json.loads(json.dumps(data)))) == [(None,) * 4]


def test_columns_other_than_the_fields_are_a_type_error():
    data = table_of().to_dict()
    data['other'] = []
    with pytest.raises(TypeError):
        Table.from_dict(Row, data)
