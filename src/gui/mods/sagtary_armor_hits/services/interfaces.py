"""What the services need of the storage, and the queries of the client's items."""
from __future__ import absolute_import, division, print_function

import abc
from collections import namedtuple

from ..models.record import Record


class Saving(object):
    """How the battles of a group of modes are kept."""

    OFF = 'off'  # not kept after the battle
    SESSION = 'session'  # in memory until the game closes or newer battles put it out
    FILE = 'file'  # in memory and in its file, but for a replay
    ALL = (OFF, SESSION, FILE)


class Overlay(object):
    """The armor overlay on the page's vehicle: the client's armor page modes, in the order of its
    menu."""

    NO_ARMOR = 'no_armor'
    NOMINAL = 'nominal'
    PENETRATION = 'penetration'  # the penetration chance
    ALL = (NO_ARMOR, NOMINAL, PENETRATION)


class BattleNotFound(Exception):
    """The repository does not have the battle."""


class BattleRepository(object):
    """The battles in memory, by their arena_unique_id."""

    __metaclass__ = abc.ABCMeta

    @abc.abstractmethod
    def add(self, battle):
        """Add the battle, in place of one with the same id."""

    @abc.abstractmethod
    def expand(self, count, older):
        """Make room for count more battles and put the older ones, not here yet, before those
        here."""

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
        """Write the battle, over the one with the same id; return the full path of its file."""

    @abc.abstractmethod
    def delete_all(self):
        """Delete the files of all the battles, each one also when another one fails; return
        whether none is left."""

    @abc.abstractmethod
    def count(self, except_ids=()):
        """Return how many battles have a file, without those of the ids and those whose file
        could not be read."""

    @abc.abstractmethod
    def load_newest(self, count, except_ids=()):
        """Return the battles of the count files saved last, without those of the ids and those
        whose file cannot be read, the battle started first first."""


class Shell(Record, namedtuple('Shell', ('kind', 'is_gold', 'caliber'))):
    """A shell of the client's items: its kind, the index in the client's SHELL_TYPES_LIST (as
    hit_points[].shell_type), whether it is a premium one, its caliber in millimeters."""

    __slots__ = ()


class VehicleItems(object):
    """The client's vehicles and shells, by the ids a battle keeps."""

    __metaclass__ = abc.ABCMeta

    @abc.abstractmethod
    def has_vehicle(self, vehicle_descriptor):
        """Tell whether the client has the vehicle (compact descriptor in hex) with its modules:
        a battle can be of another version of the game."""

    @abc.abstractmethod
    def gun_shells(self, vehicle_descriptor):
        """Return the shells (Shell) of the gun of the vehicle (compact descriptor in hex), in the
        gun's order."""

    @abc.abstractmethod
    def shell(self, compact_descr):
        """Return the shell (Shell) of the item (compact descriptor, a number); None when the item
        is not a shell or the client does not have it."""

    @abc.abstractmethod
    def extra_name(self, vehicle_descriptor, extra_index):
        """Return the client's name ('leftTrack0Health') of the extra of the vehicle (compact
        descriptor in hex) by its index: a module, a crew member."""
