# -*- coding: utf-8 -*-
"""TracerCollector: the tracers of the battle the player is in (store/tracers.py), of every shell the client sees.

- PlayerAvatar.showTracer: a shell's tracer starts (also the one going on after a ricochet).
- PlayerAvatar.stopTracer: a shell's tracer stops: it hit, or flew out of the client's sight.
- PlayerAvatar.explodeProjectile: a shell exploded: its tracer ends.
"""
import BigWorld
from Avatar import PlayerAvatar

from gui.mods.sagtary_armor_hits.collect.current_battle import currentBattle
from gui.mods.sagtary_armor_hits.collect.plain import plain
from gui.mods.sagtary_armor_hits.store.tracers import explodeProjectile, showTracer, stopTracer


class TracerCollector(object):

    def __init__(self, hooks, eventLog, store):
        # hooks: data/hooks.ClientHooks; eventLog: event_log.EventLog; store: store/battles.BattleStore, the battle the
        # player is in is there (current_battle.py).
        self._hooks = hooks
        self._log = eventLog
        self._store = store
        # (class, method name, handler) of the client's methods listened to.
        self._listened = (
            (PlayerAvatar, 'showTracer', self._onShowTracer),
            (PlayerAvatar, 'stopTracer', self._onStopTracer),
            (PlayerAvatar, 'explodeProjectile', self._onExplodeProjectile),
        )

    def install(self):
        for cls, name, handler in self._listened:
            self._hooks.listen(cls, name, handler)

    def uninstall(self):
        for cls, name, handler in self._listened:
            self._hooks.stop(cls, name, handler)

    def _onShowTracer(self, call):
        # A shell's tracer starts.
        self._log.write(call.name, call.arguments())
        current = currentBattle(self._store)
        if current is None:
            return
        current.tracers.append(showTracer(
            serverTime=BigWorld.serverTime(),
            shooterID=call.get('shooterID'),
            shotID=call.get('shotID'),
            isRicochet=call.get('isRicochet'),
            effectsIndex=call.get('effectsIndex'),
            prefabEffIndex=call.get('prefabEffIndex'),
            shellTypeIdx=call.get('shellTypeIdx'),
            shellCaliber=call.get('shellCaliber'),
            refStartPoint=plain(call.get('refStartPoint')),
            velocity=plain(call.get('velocity')),
            gravity=call.get('gravity'),
            maxShotDist=call.get('maxShotDist'),
            gunIndex=call.get('gunIndex'),
            gunInstallationIndex=call.get('gunInstallationIndex'),
        ))

    def _onStopTracer(self, call):
        # A shell's tracer stops.
        self._log.write(call.name, call.arguments())
        current = currentBattle(self._store)
        if current is None:
            return
        current.tracers.append(stopTracer(
            serverTime=BigWorld.serverTime(),
            shotID=call.get('shotID'),
            endPoint=plain(call.get('endPoint')),
        ))

    def _onExplodeProjectile(self, call):
        # A shell exploded.
        self._log.write(call.name, call.arguments())
        current = currentBattle(self._store)
        if current is None:
            return
        current.tracers.append(explodeProjectile(
            serverTime=BigWorld.serverTime(),
            shotID=call.get('shotID'),
            effectsIndex=call.get('effectsIndex'),
            prefabEffIndex=call.get('prefabEffIndex'),
            effectMaterialIndex=call.get('effectMaterialIndex'),
            shellTypeIdx=call.get('shellTypeIdx'),
            shellCaliber=call.get('shellCaliber'),
            endPoint=plain(call.get('endPoint')),
            velocityDir=plain(call.get('velocityDir')),
            speed=call.get('speed'),
            damagedDestructibles=plain(call.get('damagedDestructibles')),
        ))
