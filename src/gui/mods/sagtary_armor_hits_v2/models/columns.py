"""Columns: rows kept as a column for each field, numbers in an array.array."""
from __future__ import absolute_import, division, print_function

import math
from array import array
from collections import OrderedDict

from .record import Record

# The type code of a column of floats; the others hold integers.
FLOAT = 'd'


def _lowest(code):
    return -2 ** (array(code).itemsize * 8 - 1)


def _stored(code, value):
    # None is NaN in a column of floats and the type's lowest number in one of integers.
    if code is None or value is not None:
        return value
    return float('nan') if code == FLOAT else _lowest(code)


def _value(code, item):
    if code is None:
        return item
    if code == FLOAT:
        return None if math.isnan(item) else item
    return None if item == _lowest(code) else item


def _to_json(value):
    return value.to_dict() if isinstance(value, Record) else value


def rows(data):
    """Return the rows of JSON columns ({field: list}), each a dict; columns of different lengths
    are a ValueError."""
    lengths = set(len(column) for column in data.values())
    if len(lengths) > 1:
        raise ValueError('columns of different lengths: %r' % sorted(lengths))
    names = list(data)
    return [dict(zip(names, values)) for values in zip(*[data[name] for name in names])]


class Columns(object):
    """Rows kept as a column for each field: item i of each column is row i.

    types: {field: type code} in the fields' order. A column with a type code is an array.array
    of it (8 bytes for 'd', 4 for 'i', 1 for 'b'), one with None a list.
    """

    def __init__(self, types):
        self._types = types
        self._columns = OrderedDict(
            (name, [] if code is None else array(code)) for name, code in types.items())

    def __len__(self):
        return len(next(iter(self._columns.values())))

    def column(self, name):
        """The column of the field, to read only."""
        return self._columns[name]

    def append(self, row):
        """Add the row: {field: value} with every field."""
        for name, column in self._columns.items():
            column.append(_stored(self._types[name], row[name]))

    def row(self, index):
        """Return the row as {field: value}, in the fields' order."""
        return OrderedDict((name, _value(self._types[name], column[index]))
                           for name, column in self._columns.items())

    def to_dict(self):
        """Return the columns as JSON data: {field: list}, None as null."""
        return OrderedDict(
            (name, [_to_json(_value(self._types[name], item)) for item in column])
            for name, column in self._columns.items())
