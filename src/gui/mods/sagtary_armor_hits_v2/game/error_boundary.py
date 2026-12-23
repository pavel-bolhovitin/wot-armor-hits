"""error_boundary: keeps the mod's errors out of the client."""
from __future__ import absolute_import, division, print_function

import logging

_logger = logging.getLogger(__name__)


def error_boundary(name, callback):
    """Return the callback to give to the client: an error in it goes to game.log, never to the client,
    which gets None then, else what the callback returns.

    With the entry module this is the only place that catches errors.
    """
    def guarded(*args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except Exception:
            _logger.exception('%s failed', name)
            return None
    return guarded
