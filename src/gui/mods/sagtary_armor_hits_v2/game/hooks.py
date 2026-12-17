"""GameHooks: listeners on the methods of the client's classes."""
from __future__ import absolute_import, division, print_function

from .error_boundary import error_boundary


class GameHooks(object):
    """Wraps methods of the client: the client's one runs first, then the listener."""

    def __init__(self):
        self._is_on = True
        self._wrapped = []

    def listen(self, cls, name, listener):
        """Call listener(entity, *args) after each call; AttributeError without the method."""
        if name not in vars(cls):
            raise AttributeError('%s.%s is not in this client' % (cls.__name__, name))
        original = vars(cls)[name]
        # What lies in the class can be a hook of another mod and no plain function: it is bound to
        # the entity the way Python binds it for the client's own call.
        bind = getattr(type(original), '__get__', None)
        guarded = error_boundary('%s.%s' % (cls.__name__, name), listener)

        def wrapper(entity, *args, **kwargs):
            method = original if bind is None else bind(original, entity, type(entity))
            result = method(*args, **kwargs)
            if self._is_on:
                guarded(entity, *args, **kwargs)
            return result

        wrapper.__name__ = name
        setattr(cls, name, wrapper)
        self._wrapped.append((cls, name, original, wrapper))

    def stop(self):
        """Put the client's methods back.

        A method another mod wrapped after this one stays as it is: taking the wrapper out would
        take out the other mod's one too. It only passes the calls on then.
        """
        self._is_on = False
        for cls, name, original, wrapper in reversed(self._wrapped):
            if vars(cls)[name] is wrapper:
                setattr(cls, name, original)
        self._wrapped = []
