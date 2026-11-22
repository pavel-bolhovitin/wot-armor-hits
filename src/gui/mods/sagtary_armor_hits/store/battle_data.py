# -*- coding: utf-8 -*-
"""BattleData: one battle in memory, as its file keeps it: the battle record and its arrays, each array in the order
its records were made. A new entity is one more array here, in __init__ and toDict."""
from collections import OrderedDict


class BattleData(object):
    __slots__ = ('battle', 'hits', 'tracers')

    def __init__(self, battle):
        self.battle = battle    # battle.battle
        self.hits = []          # hits.shotHit, hits.explosionHit
        self.tracers = []       # tracers.showTracer, tracers.stopTracer, tracers.explodeProjectile

    def toDict(self):
        # The battle and its arrays, in the file's order.
        return OrderedDict((
            ('battle', self.battle),
            ('hits', self.hits),
            ('tracers', self.tracers),
        ))
