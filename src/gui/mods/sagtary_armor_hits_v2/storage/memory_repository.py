"""InMemoryBattleRepository: the battles of the session."""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict

from ..services.interfaces import BattleNotFound, BattleRepository


class InMemoryBattleRepository(BattleRepository):
    """Keeps up to limit battles; a new one over it puts the oldest one out."""

    def __init__(self, limit):
        self._limit = limit
        self._battles = OrderedDict()

    def add(self, battle):
        self._battles.pop(battle.arena_unique_id, None)
        self._battles[battle.arena_unique_id] = battle
        while len(self._battles) > self._limit:
            self._battles.popitem(last=False)

    def expand(self, count, older):
        self._limit += count
        battles = OrderedDict((battle.arena_unique_id, battle) for battle in older)
        battles.update(self._battles)
        self._battles = battles

    def has(self, arena_unique_id):
        return arena_unique_id in self._battles

    def get(self, arena_unique_id):
        if arena_unique_id not in self._battles:
            raise BattleNotFound(arena_unique_id)
        return self._battles[arena_unique_id]

    def remove(self, arena_unique_id):
        if arena_unique_id not in self._battles:
            raise BattleNotFound(arena_unique_id)
        del self._battles[arena_unique_id]

    def all(self):
        return list(self._battles.values())
