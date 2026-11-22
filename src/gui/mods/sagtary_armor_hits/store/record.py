# -*- coding: utf-8 -*-
"""record: a record of a battle file, plain JSON data: an OrderedDict with all the fields of its kind.

A kind of record lists its fields as (name, default) in its module (battle.py, hits.py, tracers.py, vehicle_state.py),
and the record has them in that order, each with its value or its default. The values are as the client gave them,
not converted: its codes, ids and names, its vectors as [x, y, z], its matrices as translation and angles
(collect/plain.py).
"""
from collections import OrderedDict


def record(fields, values):
    # The record of the fields: the values given, the defaults of the others; an error for a field it has not.
    unknown = set(values) - set(name for name, _ in fields)
    if unknown:
        raise TypeError('unknown fields: %s' % ', '.join(sorted(unknown)))
    return OrderedDict((name, values.get(name, default)) for name, default in fields)
