"""EventBus: gives each event to the trace and to its handler."""
from __future__ import absolute_import, division, print_function

import logging


class EventBus(object):
    """Calls the one handler of each event class. An error of a handler goes to the caller."""

    def __init__(self, handlers, trace):
        """Take {event class: handler(event)} and the logger of the events."""
        self._handlers = handlers
        self._trace = trace

    def handle(self, event):
        """Write the event to the trace, then call its handler."""
        if self._trace.isEnabledFor(logging.DEBUG):
            self._trace.debug(type(event).__name__,
                              extra={'server_time': event.server_time, 'data': event.to_dict()})
        self._handlers[type(event)](event)
