# -*- coding: utf-8 -*-
"""BattleStore: the battles of this session in memory (battle.Battle), by their arenaUniqueID, up to a limit: the
battle added over it puts the oldest one added out of memory. Only out of memory: the file of a battle stays.

The store keeps no order for its readers: a battle is got by its id; a list in an order of its own is the reader's.
"""
from collections import OrderedDict


class BattleStore(object):

    def __init__(self, limit):
        # limit: the most battles in memory.
        self._limit = limit
        # arenaUniqueID: Battle, in the order they were added: the first one goes out first.
        self._battles = OrderedDict()

    def get(self, arenaUniqueID):
        # The battle of the id; None when the store has not it.
        return self._battles.get(arenaUniqueID)

    def add(self, battle):
        # A battle the player entered: the newest one. A battle of the same id is replaced.
        arenaUniqueID = battle.record['arenaUniqueID']
        self._battles.pop(arenaUniqueID, None)
        self._battles[arenaUniqueID] = battle
        while len(self._battles) > self._limit:
            self._battles.popitem(last=False)
