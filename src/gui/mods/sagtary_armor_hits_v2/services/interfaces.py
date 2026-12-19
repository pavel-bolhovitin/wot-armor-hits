"""What the services need of the storage."""
from __future__ import absolute_import, division, print_function

import abc


class Saving(object):
    """How the battles of a group of modes are kept."""

    OFF = 'off'  # not kept after the battle
    SESSION = 'session'  # in memory until the game closes or newer battles put it out
    FILE = 'file'  # in memory and in its file, but for a replay
    ALL = (OFF, SESSION, FILE)


class BattleNotFound(Exception):
    """The repository does not have the battle."""


class BattleRepository(object):
    """The battles in memory, by their arena_unique_id."""

    __metaclass__ = abc.ABCMeta

    @abc.abstractmethod
    def add(self, battle):
        """Add the battle, in place of one with the same id."""

    @abc.abstractmethod
    def has(self, arena_unique_id):
        """Tell whether the battle is here."""

    @abc.abstractmethod
    def get(self, arena_unique_id):
        """Return the battle; BattleNotFound when it is not here."""

    @abc.abstractmethod
    def remove(self, arena_unique_id):
        """Remove the battle; BattleNotFound when it is not here."""

    @abc.abstractmethod
    def all(self):
        """Return all battles, the oldest first."""


class BattleArchive(object):
    """The battles on disk."""

    __metaclass__ = abc.ABCMeta

    @abc.abstractmethod
    def save(self, battle):
        """Write the battle, over the one with the same id."""

    @abc.abstractmethod
    def load_newest(self, count):
        """Return the battles of the count files saved last, the battle started first first."""
