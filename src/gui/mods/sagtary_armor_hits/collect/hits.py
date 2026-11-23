# -*- coding: utf-8 -*-
"""HitCollector: the hits of the battle the player is in (store/hits.py), on every vehicle the client sees.

- Vehicle.showDamageFromShot: a shell hit a vehicle: its arguments, its points as the client decodes them (only it
  can, in battle) and the two vehicles as the client has them.
- Vehicle.showDamageFromExplosion: a high explosive shell burst near a vehicle or on it: its arguments and the two
  vehicles.
A hit of the recorder or on it first gives the battle its two players and their vehicles (players.py), then the hit
refers to them.
"""
import BigWorld
from Vehicle import Vehicle
from VehicleEffects import DamageFromShotDecoder

from gui.mods.sagtary_armor_hits.collect.current_battle import currentBattle
from gui.mods.sagtary_armor_hits.collect.plain import plain
from gui.mods.sagtary_armor_hits.collect.players import addHitPlayers
from gui.mods.sagtary_armor_hits.collect.vehicle_state import readVehicleState
from gui.mods.sagtary_armor_hits.store.hits import decodedHitPoint, explosionHit, hitPoint, shotHit


def _hitPoints(hitPoints):
    # The hit points as the server packs them (store/hits.hitPoint).
    return [hitPoint(
        networkID=point['networkID'],
        segment=point['segment'],
        params=point['params'],
    ) for point in hitPoints or ()]


def _decodedHitPoints(vehicle, hitPoints):
    # Each hit point as the client decodes it by the vehicle's collision model (DamageFromShotDecoder.parseHitPoint:
    # store/hits.decodedHitPoint), None for one it cannot decode; None without the model. Only in battle: the model and
    # the game objects of its parts (networkID) are gone after it.
    collisions = getattr(getattr(vehicle, 'appearance', None), 'collisions', None)
    if collisions is None:
        return None
    points = []
    for point in hitPoints or ():
        decoded = DamageFromShotDecoder.parseHitPoint(point, collisions)
        if decoded is None:
            points.append(None)
            continue
        compIdx, hitEffectCode, start, end, hitType, shellType, caliber = decoded
        points.append(decodedHitPoint(
            compIdx=compIdx,
            hitEffectCode=hitEffectCode,
            start=plain(start),
            end=plain(end),
            hitType=hitType,
            shellType=shellType,
            caliber=caliber,
        ))
    return points


class HitCollector(object):

    def __init__(self, hooks, eventLog, store):
        # hooks: data/hooks.ClientHooks; eventLog: event_log.EventLog; store: store/battles.BattleStore, the battle the
        # player is in is there (current_battle.py).
        self._hooks = hooks
        self._log = eventLog
        self._store = store
        # (class, method name, handler) of the client's methods listened to.
        self._listened = (
            (Vehicle, 'showDamageFromShot', self._onShowDamageFromShot),
            (Vehicle, 'showDamageFromExplosion', self._onShowDamageFromExplosion),
        )

    def install(self):
        for cls, name, handler in self._listened:
            self._hooks.listen(cls, name, handler)

    def uninstall(self):
        for cls, name, handler in self._listened:
            self._hooks.stop(cls, name, handler)

    def _onShowDamageFromShot(self, call):
        # A shell hit a vehicle.
        vehicle = call.entity
        self._log.write(call.name, call.arguments(), vehicle.id)
        current = currentBattle(self._store)
        if current is None:
            return
        attackerID, hitPoints = call.get('attackerID'), call.get('hitPoints')
        addHitPlayers(current, vehicle.id, attackerID)
        current.addHit(shotHit(
            serverTime=BigWorld.serverTime(),
            vehicleID=vehicle.id,
            attackerID=attackerID,
            hitPoints=_hitPoints(hitPoints),
            effectsIndex=call.get('effectsIndex'),
            prefabEffIndex=call.get('prefabEffIndex'),
            damage=call.get('damage'),
            damageFactor=call.get('damageFactor'),
            lastMaterialIsShield=call.get('lastMaterialIsShield'),
            shellVelocity=call.get('shellVelocity'),
            gunInstallationIndex=call.get('gunInstallationIndex'),
            decodedHitPoints=_decodedHitPoints(vehicle, hitPoints),
            vehicle=readVehicleState(vehicle),
            attacker=readVehicleState(BigWorld.entities.get(attackerID)),
        ))

    def _onShowDamageFromExplosion(self, call):
        # A high explosive shell burst near a vehicle or on it.
        vehicle = call.entity
        self._log.write(call.name, call.arguments(), vehicle.id)
        current = currentBattle(self._store)
        if current is None:
            return
        attackerID = call.get('attackerID')
        addHitPlayers(current, vehicle.id, attackerID)
        current.addHit(explosionHit(
            serverTime=BigWorld.serverTime(),
            vehicleID=vehicle.id,
            attackerID=attackerID,
            center=plain(call.get('center')),
            effectsIndex=call.get('effectsIndex'),
            damage=call.get('damage'),
            damageFactor=call.get('damageFactor'),
            gunInstallationIndex=call.get('gunInstallationIndex'),
            vehicle=readVehicleState(vehicle),
            attacker=readVehicleState(BigWorld.entities.get(attackerID)),
        ))
