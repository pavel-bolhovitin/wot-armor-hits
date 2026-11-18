# -*- coding: utf-8 -*-
"""HitCollector: adds the hits of the battle the player is in to its Battle in the BattleStore.

It listens to the server's calls (hooks.py), reads what the client knows at each of them and makes the hits by the
rules of hit_parser.py: receivedHits (the player's vehicle was hit) and dealtHits (the player's vehicle hit another
one). The client knows the hits on the vehicles it sees, so all the player's hits are there, and the hits on the
player's vehicle; not those on a vehicle already destroyed (a wreck takes no damage, the server tells it as pierced
without damage).

- Vehicle.showDamageFromShot, showDamageFromExplosion: a hit. Its two vehicles go to the battle's vehicle catalog
  first, as they are then (vehicle_catalog.py): the hit refers to them by their index there. Then its snapshot
  (snapshots.py): each vehicle the client knows of, alive, as its minimap finds it (matrix_factory: the vehicle's
  entity when the client sees it, else the arena's positions), added to the catalog the same way; where it is, its
  hull's heading (the entity's matrix) and its turret's (the turret's node) when the client sees it, the camera's
  heading (its inverse view matrix) on the player's vehicle, when it was taken, the hit's time, and the hit: its
  shooter and target by their index in the catalog, the shot's data from the hit's tracer (where the shell was fired,
  its direction then), without one its horizontal direction from the way through the armor. The client decodes its
  points (DamageFromShotDecoder.parseHitPoint, by the parts of the vehicle's collision model); the hit gets the
  distance between its vehicles when the client sees the shooter, the battle time, the target's pose (its turret,
  gun, hull on its chassis and steered wheels, as the client shows them). A splash keeps where the shell burst, in
  the hit vehicle's chassis space (like the points), even when it burst on the ground nearby. The premium flag of the
  player's own shell is the player's current shell's. The player's shell gets its mechanic shot mode by the gun's shell
  params switcher, when the gun has one (its dynamic component ShellParamsSwitcherController: publicStatus): the server
  sends no battle event of a shell without damage or crits, and the event replaces this mode when it comes.
- PlayerAvatar.onBattleEvents, showVehicleDamageInfo, showOwnVehicleHitDirection: more about the hit of the same
  vehicle (hit_parser.HitPairing), the mechanic shot mode among it. The client tells which modules it damaged only on
  the player's own vehicle. The heading of a hit on the player's vehicle (showOwnVehicleHitDirection: every such hit
  has it, of a shooter the client does not see too) is the shot's horizontal direction when the snapshot's hit has
  none.
- PlayerAvatar.showTracer, stopTracer, explodeProjectile: the shells in flight and where they ended, for the hit's
  tracer (hit_parser.Tracers): the shell's direction at the first point, where it was fired and its direction then.
"""
import logging

import BigWorld
import Math
from Avatar import PlayerAvatar
from constants import ARENA_PERIOD, ATTACK_REASON, ATTACK_REASON_INDICES, DAMAGE_INFO_CODES
from PlayerEvents import g_playerEvents
from Vehicle import Vehicle
from VehicleEffects import DamageFromShotDecoder
from vehicle_systems.tankStructure import TankPartIndexes, TankPartNames

from gui.mods.sagtary_armor_hits.data import hit_parser, vehicle_catalog
from gui.mods.sagtary_armor_hits.data.hits import ownShellIsGold
from gui.mods.sagtary_armor_hits.data.snapshots import PositionSource, Snapshot, SnapshotHit, SnapshotVehicle

_logger = logging.getLogger('sagtary.armor_hits')

# The attack reason of a shell (the client's index).
_SHOT_REASON = ATTACK_REASON_INDICES[ATTACK_REASON.SHOT]
# The vehicle's dynamic component of the shell params switcher mechanic (its DefaultKeyName).
_SWITCHER_COMPONENT = 'shellParamsSwitcherController'
# Decimals of the positions and headings of a snapshot: about all the client's 32-bit floats have.
_SNAPSHOT_DECIMALS = 6


def _chassisPoint(vehicle, point):
    # A point of the scene in the vehicle's chassis space (the node the client puts the chassis hit effects on, else
    # the vehicle's own matrix), () when not known.
    try:
        nodeName = TankPartNames.getActualNodeNameByPartName(TankPartNames.CHASSIS)
        matrix = Math.Matrix(vehicle.appearance.compoundModel.node(nodeName))
    except Exception:
        try:
            matrix = Math.Matrix(vehicle.matrix)
        except Exception:
            return ()
    matrix.invert()
    return hit_parser.vector(matrix.applyPoint(Math.Vector3(point)))


def _battleTime(arena):
    # Seconds since the battle period started; 0 before it.
    if arena is None or arena.period != ARENA_PERIOD.BATTLE:
        return 0.0
    return max(0.0, BigWorld.serverTime() - (arena.periodEndTime - arena.periodLength))


def _lastCalibratedShot(vehicleID):
    # The server time of the last calibrated shot of the vehicle's shell params switcher (its
    # ShellParamsSwitcherController), 0 for none; None without a switcher.
    vehicle = BigWorld.entities.get(vehicleID)
    controller = (getattr(vehicle, 'dynamicComponents', None) or {}).get(_SWITCHER_COMPONENT)
    if controller is None:
        return None
    try:
        publicStatus = controller.publicStatus
        return publicStatus.lastActiveShotTimestamp if publicStatus is not None else None
    except Exception:
        _logger.exception('hits: no shell params switcher of vehicle %s', vehicleID)
        return None


def _partMatrix(vehicle, part):
    # The world matrix of the node the client puts the hit effects of the vehicle's part on (its points' space); None.
    try:
        nodeName = TankPartNames.getActualNodeNameByPartName(TankPartIndexes.getName(part))
        return Math.Matrix(vehicle.appearance.compoundModel.node(nodeName))
    except Exception:
        return None


def _snapshotNumber(value):
    # A position's coordinate or a heading of a snapshot, to its decimals.
    return round(float(value), _SNAPSHOT_DECIMALS)


def _cameraYaw():
    # Radians of the camera's heading in the world; None when not known.
    try:
        return _snapshotNumber(Math.Matrix(BigWorld.camera().invViewMatrix).yaw)
    except Exception:
        return None


def _snapshotVehicle(arena, vehicleID):
    # The vehicle as the client knows it now, as its minimap finds it (matrix_factory.getVehicleMPAndLocation); None
    # when it knows nothing of it or the vehicle is destroyed.
    if not (arena.vehicles.get(vehicleID) or {}).get('isAlive'):
        return None
    vehicle = BigWorld.entities.get(vehicleID)
    if vehicle is not None and getattr(vehicle, 'isStarted', False):
        position, turret = vehicle.position, _partMatrix(vehicle, TankPartIndexes.TURRET)
        return SnapshotVehicle(position=tuple(_snapshotNumber(item) for item in (position.x, position.y, position.z)),
                               positionSource=PositionSource.VISIBLE,
                               hullYaw=_snapshotNumber(Math.Matrix(vehicle.matrix).yaw),
                               turretYaw=_snapshotNumber(turret.yaw) if turret is not None else None)
    position = arena.positions.get(vehicleID)
    if position is None:
        return None
    return SnapshotVehicle(position=tuple(_snapshotNumber(item) for item in position),
                           positionSource=PositionSource.MINIMAP)


def _snapshot(arena, catalog, playerVehicleID, battleTime, hit):
    # (the catalog, the Snapshot) of the vehicles the client knows now, each added to the catalog first, and of the hit
    # (SnapshotHit); battleTime: seconds since the battle started.
    vehicles = []
    for vehicleID in sorted(arena.vehicles):
        vehicle = _snapshotVehicle(arena, vehicleID)
        if vehicle is None:
            continue
        catalog, index = vehicle_catalog.withVehicle(catalog, vehicle_catalog.playerVehicle(arena, vehicleID))
        vehicles.append(vehicle.replace(vehicleIndex=index,
                                        cameraYaw=_cameraYaw() if vehicleID == playerVehicleID else None))
    vehicles = tuple(sorted(vehicles, key=lambda vehicle: vehicle.vehicleIndex))
    return catalog, Snapshot(time=battleTime, vehicles=vehicles, hits=(hit,))


def _vehiclePose(vehicle):
    # The vehicle's pose as the client shows it; None without its model.
    if getattr(vehicle, 'appearance', None) is None:
        return None
    try:
        return hit_parser.vehiclePose(vehicle.getAimParams())
    except Exception:
        _logger.exception('hits: no pose of vehicle %s', vehicle.id)
        return None


def _distance(vehicleID, otherID):
    # Metres between two vehicles the client sees, 0 when it does not see one of them.
    vehicle, other = BigWorld.entities.get(vehicleID), BigWorld.entities.get(otherID)
    if vehicle is None or other is None:
        return 0.0
    return round((vehicle.position - other.position).length, 1)


def _decodedPoints(vehicle, hitPoints):
    # The hit points as the client decodes them by the vehicle's collision model; none without the model.
    collisions = vehicle.appearance.collisions if getattr(vehicle, 'appearance', None) is not None else None
    if collisions is None:
        return []
    decoded = (DamageFromShotDecoder.parseHitPoint(hitPoint, collisions) for hitPoint in hitPoints or ())
    return [point for point in decoded if point is not None]


def _ownShellIsGold(player, shellType):
    # The player's shell of a dealt hit: the server does not tell whether it was a premium one.
    try:
        ammo = player.guiSessionProvider.shared.ammo
        isGold = ownShellIsGold(player.vehicleTypeDescriptor, shellType, ammo.getCurrentShellCD())
    except Exception:
        isGold = None
    return bool(isGold)


class HitCollector(object):

    def __init__(self, store, hooks):
        self._store = store
        self._hooks = hooks
        self._pairing = hit_parser.HitPairing()
        self._tracers = hit_parser.Tracers()
        # (class, method name, listener) of the calls listened to.
        self._listened = (
            (Vehicle, 'showDamageFromShot', self._onVehicleHit),
            (Vehicle, 'showDamageFromExplosion', self._onVehicleHit),
            (PlayerAvatar, 'onBattleEvents', self._onBattleEvents),
            (PlayerAvatar, 'showVehicleDamageInfo', self._onDamageInfo),
            (PlayerAvatar, 'showOwnVehicleHitDirection', self._onHitDirection),
            (PlayerAvatar, 'showTracer', self._onTracer),
            (PlayerAvatar, 'stopTracer', self._onTracerEnd),
            (PlayerAvatar, 'explodeProjectile', self._onTracerEnd),
        )

    def install(self):
        for cls, name, listener in self._listened:
            self._hooks.listen(cls, name, listener)
        g_playerEvents.onAvatarBecomeNonPlayer += self._reset

    def uninstall(self):
        g_playerEvents.onAvatarBecomeNonPlayer -= self._reset
        for cls, name, listener in self._listened:
            self._hooks.stop(cls, name, listener)
        self._reset()

    def _reset(self, *args):
        self._pairing.reset()
        self._tracers.reset()

    def _onVehicleHit(self, call):
        vehicle, player = call.entity, BigWorld.player()
        attackerID = call.get('attackerID')
        side = hit_parser.hitSide(vehicle.id, attackerID, getattr(player, 'playerVehicleID', None))
        if side is None:
            return
        field, otherID = side
        # A shell on a destroyed vehicle does nothing: not a hit. The shell that destroys it comes while it is alive.
        if not vehicle.isAlive():
            return
        battle = self._store.getBattle(player.arenaUniqueID)
        if battle is None:
            return
        catalog, shooterIndex = battle.vehicleCatalog, None
        if attackerID:
            catalog, shooterIndex = vehicle_catalog.withVehicle(
                catalog, vehicle_catalog.playerVehicle(player.arena, attackerID))
        catalog, targetIndex = vehicle_catalog.withVehicle(
            catalog, vehicle_catalog.playerVehicle(player.arena, vehicle.id))
        # The hit and its snapshot have one time.
        battleTime, now = _battleTime(player.arena), BigWorld.serverTime()
        key = (field, otherID)
        # The hit's tracer, found at the hit's world point; a direction at the hit when there is no tracer.
        tracer, hitDirection = None, None
        if call.name == 'showDamageFromShot':
            hit = hit_parser.shotHit(field, call.get('damage'), _decodedPoints(vehicle, call.get('hitPoints')))
            point = hit.vehiclePoints[0] if hit.vehiclePoints else None
            matrix = _partMatrix(vehicle, point.tankPartIndex) if point is not None else None
            if matrix is not None:
                tracer = self._tracers.forHit(attackerID, now, hit_parser.hitPointInWorld(matrix, point))
                hit = hit.replace(shotDirection=hit_parser.shotDirection(tracer, matrix, point))
                hitDirection = hit_parser.armorWay(matrix, point)
            if field == 'dealtHits':
                hit = hit.replace(isGoldShell=_ownShellIsGold(player, hit.shellType),
                                  mechanicShotMode=hit_parser.switcherShotMode(hit.shellType, now,
                                                                               _lastCalibratedShot(attackerID)))
        else:
            center = call.get('center')
            hit = hit_parser.splashHit(field, call.get('damage'),
                                      _chassisPoint(vehicle, center) if center is not None else ())
            if center is not None:
                tracer = self._tracers.forHit(attackerID, now, Math.Vector3(center))
        if tracer is None and hitDirection is None:
            heading = self._pairing.pendingHeading(key, now)
            hitDirection = hit_parser.yawDirection(heading) if heading is not None else None
        snapshotHit = SnapshotHit(shooterVehicleIndex=shooterIndex, targetVehicleIndex=targetIndex,
                                  shotStartPosition=hit_parser.shotStart(tracer),
                                  shotVector=hit_parser.shotVector(tracer, hitDirection))
        try:
            catalog, snapshot = _snapshot(player.arena, catalog, getattr(player, 'playerVehicleID', None), battleTime,
                                          snapshotHit)
        except Exception:
            _logger.exception('hits: no snapshot in battle %s', battle.battleId)
            snapshot = None
        hit = hit.replace(time=battleTime, shooterVehicleIndex=shooterIndex,
                          targetVehicleIndex=targetIndex, distance=_distance(vehicle.id, attackerID),
                          targetPose=_vehiclePose(vehicle),
                          snapshotIndex=len(battle.snapshots) if snapshot is not None else None)
        hit = self._pairing.withPending(key, hit, now)
        hits = getattr(battle, field) + (hit,)
        self._pairing.noteHit(key, now, battle.battleId, len(hits) - 1)
        snapshots = battle.snapshots + ((snapshot,) if snapshot is not None else ())
        self._store.update(battle.replace(vehicleCatalog=catalog, snapshots=snapshots, **{field: hits}))

    def _onTracer(self, call):
        # A shell in flight, not one going on after a ricochet: where it starts and its velocity.
        if call.get('isRicochet'):
            return
        self._tracers.add(call.get('shooterID'), call.get('shotID'), BigWorld.serverTime(),
                          Math.Vector3(call.get('refStartPoint')), Math.Vector3(call.get('velocity')),
                          call.get('gravity') or 0.0)

    def _onTracerEnd(self, call):
        # A shell's tracer ended (stopTracer, explodeProjectile): where, in the world, for the hit it may be.
        point = call.get('endPoint')
        if point is not None:
            self._tracers.end(call.get('shotID'), BigWorld.serverTime(), Math.Vector3(point))

    def _onBattleEvents(self, call):
        for event in call.get('events') or ():
            field = hit_parser.eventSide(event['eventType'])
            if field is not None:
                self._addInfo((field, event['targetID']), hit_parser.eventInfo(event['eventType'], event['details']))

    def _onDamageInfo(self, call):
        # What a shell of the attacker (entityID) did to the player's vehicle: a module or a crew member damaged, the
        # vehicle destroyed. The extra index 0 is none.
        avatar = call.entity
        vehicleID, damageIndex = call.get('vehicleID'), call.get('damageIndex')
        extraIndex, attackerID = call.get('extraIndex'), call.get('entityID')
        if vehicleID != getattr(avatar, 'playerVehicleID', None):
            return
        code = DAMAGE_INFO_CODES[damageIndex]
        if not hit_parser.isShotCode(code):
            return
        extra = avatar.vehicleTypeDescriptor.extras[extraIndex].name if extraIndex else ''
        self._addInfo(('receivedHits', attackerID), {'damagedDevices': (hit_parser.shotDevice(code, extra),)})

    def _onHitDirection(self, call):
        # The crits mask of a shell's hit on the player's vehicle (not a ramming, a fire, ...): the kinds of modules
        # and crew it damaged; and the hit's heading. It comes right after the hit mostly, every hit has it.
        if call.get('damagedID') != getattr(call.entity, 'playerVehicleID', None):
            return
        if call.get('attackReasonID') != _SHOT_REASON:
            return
        key = ('receivedHits', call.get('attackerID'))
        crits = hit_parser.hitCrits(call.get('crits'))
        if crits:
            self._addInfo(key, {'crits': crits})
        heading = call.get('hitDirYaw')
        if heading is not None:
            self._addHeading(key, heading)

    def _addHeading(self, key, heading):
        # The hit's heading: the shot's horizontal direction of the key's last hit within the pairing time when its
        # snapshot's hit has no direction (no tracer, no points), or kept for the hit to come.
        now = BigWorld.serverTime()
        last = self._pairing.lastHit(key, now)
        battle = self._store.getBattle(last[0]) if last is not None else None
        if battle is None:
            self._pairing.keepHeading(key, now, heading)
            return
        hit = getattr(battle, key[0])[last[1]]
        index = hit.snapshotIndex
        if index is None or not 0 <= index < len(battle.snapshots):
            return
        snapshot = battle.snapshots[index]
        for hitIndex, snapshotHit in enumerate(snapshot.hits):
            if (snapshotHit.shooterVehicleIndex, snapshotHit.targetVehicleIndex) != (hit.shooterVehicleIndex,
                                                                                     hit.targetVehicleIndex):
                continue
            if snapshotHit.shotVector is None:
                snapshotHit = snapshotHit.replace(
                    shotVector=hit_parser.shotVector(None, hit_parser.yawDirection(heading)))
                hits = snapshot.hits[:hitIndex] + (snapshotHit,) + snapshot.hits[hitIndex + 1:]
                snapshots = battle.snapshots[:index] + (snapshot.replace(hits=hits),) + battle.snapshots[index + 1:]
                self._store.update(battle.replace(snapshots=snapshots))
            return

    def _addInfo(self, key, info):
        # Adds the info to the last hit of the key within the pairing time, or keeps it for the hit to come.
        now = BigWorld.serverTime()
        last = self._pairing.lastHit(key, now)
        battle = self._store.getBattle(last[0]) if last is not None else None
        if battle is None:
            self._pairing.keep(key, now, info)
            return
        field = key[0]
        hits, index = getattr(battle, field), last[1]
        hits = hits[:index] + (hit_parser.withInfo(hits[index], info),) + hits[index + 1:]
        self._store.update(battle.replace(**{field: hits}))
