"""Columns and Table: rows kept as a column for each field, numbers in an array.array."""
from __future__ import absolute_import, division, print_function

import math
from array import array
from bisect import bisect_left
from collections import OrderedDict

from .record import Record

# The type code of a column of floats; the others hold integers.
FLOAT = 'd'


def _none_item(code):
    # The item that is None: the lowest number of a signed type ('b', 'h', 'i'), the highest of
    # an unsigned one ('B', 'H', 'I').
    bits = array(code).itemsize * 8
    return 2 ** bits - 1 if code.isupper() else -2 ** (bits - 1)


def _stored(code, value):
    # None is NaN in a column of floats.
    if code is None or value is not None:
        return value
    return float('nan') if code == FLOAT else _none_item(code)


def _value(code, item):
    if code is None:
        return item
    if code == FLOAT:
        return None if math.isnan(item) else item
    return None if item == _none_item(code) else item


def _to_json(value):
    return value.to_dict() if isinstance(value, Record) else value


def index_in(index, length):
    """Return the index of a row of the length, a negative one counted from the end; one out of
    range is an IndexError."""
    if index < 0:
        index += length
    if not 0 <= index < length:
        raise IndexError(index)
    return index


def checked(data, names):
    """Return the JSON columns when they are the names; others are a TypeError."""
    if set(data) != set(names):
        raise TypeError('columns %r, not %r' % (sorted(data), sorted(names)))
    return data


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
    of it ('d' 8 bytes, 'i' and unsigned 'I' 4, 'b' 1), one with None a list.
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

    def rows_of(self, name, value):
        """The rows whose value of the field is the value: a range, the column sorted."""
        column = self._columns[name]
        return range(bisect_left(column, value), bisect_left(column, value + 1))

    def append(self, row):
        """Add the row: {field: value} with every field."""
        for name, column in self._columns.items():
            column.append(_stored(self._types[name], row[name]))

    def set(self, index, row):
        """Put the row ({field: value} with every field) in the place of the one at the index."""
        for name, column in self._columns.items():
            column[index] = _stored(self._types[name], row[name])

    def row(self, index):
        """Return the row as {field: value}, in the fields' order."""
        return OrderedDict((name, _value(self._types[name], column[index]))
                           for name, column in self._columns.items())

    def to_dict(self):
        """Return the columns as JSON data: {field: list}, None as null."""
        return OrderedDict(
            (name, [_to_json(_value(self._types[name], item)) for item in column])
            for name, column in self._columns.items())


class Table(object):
    """Records of one class kept as columns, read and changed like a list of them.

    record_class.TYPES: {field: type code} of the fields kept in an array.array; any other field
    is a list. A record is made when it is read.
    """

    def __init__(self, record_class):
        self._record_class = record_class
        self._columns = Columns(OrderedDict(
            (name, record_class.TYPES.get(name)) for name in record_class._fields))

    def __len__(self):
        return len(self._columns)

    def __getitem__(self, index):
        """Return the record; a negative index counts from the end."""
        return self._record_class(**self._columns.row(index_in(index, len(self))))

    def __setitem__(self, index, record):
        """Put the record in the place of the one at the index."""
        self._columns.set(index_in(index, len(self)), record._asdict())

    def __iter__(self):
        return (self[index] for index in range(len(self)))

    def append(self, record):
        """Add the record at the end."""
        self._columns.append(record._asdict())

    def extend(self, records):
        """Add the records at the end, in their order."""
        for record in records:
            self.append(record)

    def to_dict(self):
        """Return the records as JSON data: {field: list}, None as null."""
        return self._columns.to_dict()

    @classmethod
    def from_dict(cls, record_class, data):
        """Make the table from its JSON data; columns other than the fields are a TypeError."""
        table = cls(record_class)
        table.extend(record_class.from_dict(row)
                     for row in rows(checked(data, record_class._fields)))
        return table
