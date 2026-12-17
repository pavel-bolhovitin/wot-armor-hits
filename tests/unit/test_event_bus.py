from __future__ import absolute_import, division, print_function

import logging

import pytest
from sagtary_armor_hits_v2.models.events import AvatarLeft
from sagtary_armor_hits_v2.services.event_bus import EventBus

EVENT = AvatarLeft(1, None)


@pytest.fixture
def trace(caplog):
    logger = logging.getLogger('tests.event')
    logger.setLevel(logging.DEBUG)
    return logger


def test_the_event_goes_to_the_trace_before_its_handler(trace, caplog):
    def fail(event):
        raise ValueError(event)

    with pytest.raises(ValueError):
        EventBus({AvatarLeft: fail}, trace).handle(EVENT)
    record, = caplog.records
    assert record.getMessage() == 'AvatarLeft'
    assert (record.server_time, record.data) == (None, EVENT.to_dict())


def test_nothing_is_traced_when_the_trace_is_off(trace, caplog):
    trace.setLevel(logging.CRITICAL + 1)
    handled = []
    EventBus({AvatarLeft: handled.append}, trace).handle(EVENT)
    assert handled == [EVENT]
    assert caplog.records == []


def test_an_event_without_a_handler_is_an_error(trace):
    with pytest.raises(KeyError):
        EventBus({}, trace).handle(EVENT)
