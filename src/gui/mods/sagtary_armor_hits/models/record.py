"""Record: the base of the mod's value objects."""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict


def _to_json(value):
    if isinstance(value, Record):
        return value.to_dict()
    if isinstance(value, tuple):
        return [_to_json(item) for item in value]
    return value


def _from_json(value, record_class):
    if isinstance(value, (list, tuple)):
        return tuple(_from_json(item, record_class) for item in value)
    if record_class is None or value is None:
        return value
    return record_class.from_dict(value)


class Record(object):
    """A namedtuple with a JSON form: X.from_dict(x.to_dict()) == x.

    A sequence is a tuple in a record and a list in JSON. A missing or unknown field is a
    TypeError.
    """

    __slots__ = ()

    # {field: record class} of the fields that hold a record or a sequence of records.
    NESTED = {}
    # {field: array.array type code} of the fields kept in an array.array in a Table.
    TYPES = {}

    def to_dict(self):
        """Return the fields as JSON data, in their order."""
        return OrderedDict((name, _to_json(getattr(self, name))) for name in self._fields)

    @classmethod
    def from_dict(cls, data):
        """Make the record from its JSON data."""
        return cls(**{name: _from_json(value, cls.NESTED.get(name))
                      for name, value in data.items()})
