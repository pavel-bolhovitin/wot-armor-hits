# -*- coding: utf-8 -*-
"""The hits (hits.py) from the server's calls about them: what the calls carry and what the client knows at them.

Nothing here reads the client: hit_collector.py reads it in battle (the decoded hit points, the vehicles, the times)
and gives it here, so the same rules can make the hits from any source of the same data.

- hitSide: whose hit it is: receivedHits (the player's vehicle was hit), dealtHits (the player's vehicle hit another
  one), none for the other vehicles' hits.
- shotHit, splashHit: a shell's hit of a side from its hit points as the client decodes them (DamageFromShotDecoder.
  parseHitPoint), a high explosive splash from where it burst.
- eventInfo, shotDevice, hitCrits, withInfo: what more the client's battle events (PlayerAvatar.onBattleEvents, the
  source of its damage log), its damage info of the player's vehicle (PlayerAvatar.showVehicleDamageInfo) and the
  crits mask of a hit on it (PlayerAvatar.showOwnVehicleHitDirection) tell about a hit: crits, a premium shell, the
  mechanic shot mode, the modules and crew the shell damaged.
- switcherShotMode: the mechanic shot mode of a shell of the player without a battle event, by the gun's shell params
  switcher (the client's ShellParamsSwitcherController).
- HitPairing: the events and the hit of the same vehicle within _PAIRING_TIME before or after it are one hit.
- vehiclePose: the target's pose from what the client shows of it.
- Tracers: the shooters' tracers (PlayerAvatar.showTracer: where the shell starts, its velocity and gravity, as
  floats) and where they ended (PlayerAvatar.stopTracer, explodeProjectile). The tracer of a hit (forHit) is the
  shooter's one that ended just before the hit at its point, else the one in flight whose way passes the point nearest,
  within _TRACER_MISS metres; none when there was no such tracer.
- shotDirection: the shell's direction at the first point, in the point's part space, from the hit's tracer.
- shotStart, shotVector: where the shell was fired and its direction then, in the world, from the hit's tracer; without
  one only the horizontal direction is known, from a direction at the hit (the way through the armor, the hit's
  heading the server tells for the player's vehicle), at height 0.
"""
import math

import Math
from BattleFeedbackCommon import BATTLE_EVENT_TYPE, NONE_SHELL_TYPE
from constants import ATTACK_REASON, ATTACK_REASON_INDICES, BATTLE_LOG_MECHANIC_SHOT, SHELL_TYPES, SHELL_TYPES_LIST
from gui.shared.crits_mask_parser import critsParserGenerator

from gui.mods.sagtary_armor_hits.data.hits import (DamagedDevice, DealtHit, HitCrit, HitPoint, ReceivedHit,
                                                    VehiclePose, effectName)

# Decimals of the hit point coordinates in metres: the server sends them to about 1 cm; of a direction's; of a caliber
# in millimetres: the server sends it to 0.1 mm; of an angle in radians.
_POINT_DECIMALS = 3
_DIRECTION_DECIMALS = 4
_CALIBER_DECIMALS = 1
_ANGLE_DECIMALS = 4
# The record of a hit by the Battle field of its side.
_HIT_RECORDS = {'receivedHits': ReceivedHit, 'dealtHits': DealtHit}
# The client's battle events (BattleFeedbackCommon.BATTLE_EVENT_TYPE) that tell more about a hit: the side of the
# hit; the event's targetID is the other vehicle (the target of the player's hit, the attacker of a received one).
_EVENT_SIDES = {
    BATTLE_EVENT_TYPE.DAMAGE: 'dealtHits',
    BATTLE_EVENT_TYPE.CRIT: 'dealtHits',
    BATTLE_EVENT_TYPE.RECEIVED_DAMAGE: 'receivedHits',
    BATTLE_EVENT_TYPE.RECEIVED_CRIT: 'receivedHits',
    BATTLE_EVENT_TYPE.TANKING: 'receivedHits',
}
_CRIT_EVENTS = (BATTLE_EVENT_TYPE.CRIT, BATTLE_EVENT_TYPE.RECEIVED_CRIT)
# The attack reason of a shell (the client's index).
_SHOT_REASON = ATTACK_REASON_INDICES[ATTACK_REASON.SHOT]
# The shell kinds the guns with the shell params switcher change (their modifiedShells): their high explosive shell has
# one mode.
_SWITCHER_SHELL_KINDS = (SHELL_TYPES.ARMOR_PIERCING, SHELL_TYPES.ARMOR_PIERCING_CR, SHELL_TYPES.HOLLOW_CHARGE)
# The most seconds between the time the switcher keeps of a calibrated shot and that shell's hit: the hit comes about
# 0.06 s after it at any distance, the next shot only after the gun's reload.
_CALIBRATED_SHOT_SECONDS = 1.0
# The client's damage info codes of a shell have this in their names (DEVICE_CRITICAL_AT_SHOT, DEATH_FROM_SHOT, ...).
_SHOT_CODE = 'SHOT'
# The server tells the event and the client shows the shell hit at about the same time, either one first (the hit
# waits for the shell's flight): an event and a hit of the same vehicle within this many seconds are one hit.
_PAIRING_TIME = 1.5
# Seconds a shooter's tracer is kept for its hit (an artillery shell flies a few seconds); metres its way may pass the
# hit point by (the point is packed to about 1-4 cm, the vehicle moves) and still be the hit's shell.
_TRACER_TIME = 10.0
_TRACER_MISS = 2.5
# Seconds after its end a tracer is still the shell of a hit (its stopTracer or explodeProjectile comes in the frame of
# the hit, before it, or a server tick before); metres its end may be from the hit point (the shell's end is on the
# vehicle's armor, the hit point in the middle of the way through it).
_TRACER_END_TIME = 0.3
_TRACER_END_MISS = 10.0


def vector(value):
    # (x, y, z) of a vector, rounded as the hits keep points.
    return tuple(round(item, _POINT_DECIMALS) for item in (value.x, value.y, value.z))


def _shellType(index):
    # SHELL_TYPES_LIST index of a decoded hit point, as the shell kind name.
    return SHELL_TYPES_LIST[index] if 0 <= index < len(SHELL_TYPES_LIST) else ''


def hitSide(vehicleID, attackerID, playerVehicleID):
    # (the Battle field of the hit of the attacker on the vehicle, the other vehicle's id); None when it is not the
    # player's.
    if vehicleID == playerVehicleID:
        return 'receivedHits', attackerID
    if attackerID == playerVehicleID:
        return 'dealtHits', vehicleID
    return None


def shotHit(side, damage, decodedPoints):
    # A shell's hit of the side (hitSide's Battle field) from its points as DamageFromShotDecoder.parseHitPoint gives
    # them: (part index, hit effect, start, end, hit type, shell type index, caliber). All of them, on any part; the
    # shell type and the caliber are the same at all the points of a shell, but for those without them.
    points, shellType, caliber = [], '', 0.0
    for part, effect, start, end, hitType, shellTypeIndex, pointCaliber in decodedPoints:
        shellType = shellType or _shellType(shellTypeIndex)
        caliber = caliber or round(pointCaliber, _CALIBER_DECIMALS)
        points.append(HitPoint(tankPartIndex=part, start=vector(start), end=vector(end), effect=effectName(effect),
                               hitType=effectName(hitType)))
    return _HIT_RECORDS[side](damage=damage or 0, shellType=shellType, caliber=caliber, points=tuple(points))


def splashHit(side, damage, center):
    # A high explosive splash of the side; center: where it burst in the hit vehicle's chassis space, () when not known.
    return _HIT_RECORDS[side](shellType=SHELL_TYPES.HIGH_EXPLOSIVE, damage=damage or 0, isSplash=True,
                              splashCenter=center)


def vehiclePose(aimParams):
    # The target's pose. aimParams: (turret yaw, gun pitch) as Vehicle.getAimParams gives them.
    turretYaw, gunPitch = aimParams
    return VehiclePose(turretYaw=round(turretYaw, _ANGLE_DECIMALS), gunPitch=round(gunPitch, _ANGLE_DECIMALS))


def eventSide(eventType):
    # The Battle field of the hits a battle event tells about, None for an event about none.
    return _EVENT_SIDES.get(eventType)


def eventInfo(eventType, details):
    # {Hit field: value} of a battle event: crits, a premium shell, the mechanic shot mode. The events of the player's
    # own hits do not tell the shell (NONE_SHELL_TYPE): no premium flag from them. A hit on the player's vehicle has its
    # crits from its own crits mask (hitCrits): the event comes later, with the events of a few hits at once.
    if eventType in _CRIT_EVENTS:
        unpacked = BATTLE_EVENT_TYPE.unpackCrits(details)
        critsCount, _, shellTypeID, isGold = unpacked[:4]
        info = {'critsCount': critsCount} if eventType == BATTLE_EVENT_TYPE.CRIT else {}
    else:
        unpacked = BATTLE_EVENT_TYPE.unpackDamage(details)
        shellTypeID, isGold = unpacked[3:5]
        info = {}
    if shellTypeID != NONE_SHELL_TYPE:
        info['isGoldShell'] = bool(isGold)
    # The attacker's mechanic shot mode is the last value of both; only a shell's event tells it, a fire or a ramming
    # of the same vehicle soon after the hit is not to change it.
    if unpacked[1] == _SHOT_REASON:
        info['mechanicShotMode'] = _mechanicShotModeName(unpacked[-1])
    return info


def _mechanicShotModeName(code):
    # The constants.BATTLE_LOG_MECHANIC_SHOT name of a code; NOT_DEFINED for a code the client has no name for.
    try:
        return BATTLE_LOG_MECHANIC_SHOT(code).name
    except ValueError:
        return BATTLE_LOG_MECHANIC_SHOT.NOT_DEFINED.name


def switcherShotMode(shellType, now, lastCalibratedShot):
    # The constants.BATTLE_LOG_MECHANIC_SHOT name of a shell of the player without a battle event, by the gun's shell
    # params switcher. now: the server time of the hit; lastCalibratedShot: the server time of the switcher's last
    # calibrated shot, 0 for none, None when the gun has no switcher.
    if lastCalibratedShot is None or shellType not in _SWITCHER_SHELL_KINDS:
        return BATTLE_LOG_MECHANIC_SHOT.NOT_DEFINED.name
    if abs(now - lastCalibratedShot) <= _CALIBRATED_SHOT_SECONDS:
        return BATTLE_LOG_MECHANIC_SHOT.SHELL_SWITCHER_CHARGED.name
    return BATTLE_LOG_MECHANIC_SHOT.SHELL_SWITCHER_NOT_CHARGED.name


def isShotCode(code):
    # The damage info code (a constants.DAMAGE_INFO_CODES name) is about a shell.
    return _SHOT_CODE in code


def shotDevice(code, extra):
    # The module or crew member of the vehicle's extra (its name, '' for none) the code tells about.
    return DamagedDevice(code=code, extra=extra)


def hitCrits(mask):
    # The kinds of modules and crew a hit's crits mask tells, by the client's names, in a fixed order.
    return tuple(HitCrit(kind=kind, device=device) for kind, device in sorted(critsParserGenerator(mask or 0)))


def withInfo(hit, info):
    # The hit with the info of an event: the damaged devices are added to those it has, the others replaced.
    devices = info.get('damagedDevices')
    if devices:
        info = dict(info, damagedDevices=hit.damagedDevices + devices)
    return hit.replace(**info)


class HitPairing(object):
    # The hits and the events of each (Battle field, other vehicle id) key, by their server times.

    def __init__(self):
        # {key: (server time, battle id, hit index)}: the last hit, for the events after it.
        self._lastHits = {}
        # {key: [(server time, info)]}: events that came before their hit.
        self._pendingEvents = {}
        # {key: (server time, heading)}: the heading of a hit on the player's vehicle that came before the hit.
        self._pendingHeadings = {}

    def reset(self):
        self._lastHits = {}
        self._pendingEvents = {}
        self._pendingHeadings = {}

    def withPending(self, key, hit, now):
        # The hit with the info of the key's events that came within _PAIRING_TIME before it.
        for eventTime, info in self._pendingEvents.pop(key, ()):
            if now - eventTime <= _PAIRING_TIME:
                hit = withInfo(hit, info)
        return hit

    def noteHit(self, key, now, battleID, index):
        self._lastHits[key] = (now, battleID, index)

    def lastHit(self, key, now):
        # (battle id, hit index) of the key's hit within _PAIRING_TIME before, None.
        last = self._lastHits.get(key)
        if last is None or now - last[0] > _PAIRING_TIME:
            return None
        return last[1], last[2]

    def keep(self, key, now, info):
        # An event's info for the key's hit to come.
        self._pendingEvents.setdefault(key, []).append((now, info))

    def keepHeading(self, key, now, heading):
        # The heading of the key's hit to come.
        self._pendingHeadings[key] = (now, heading)

    def pendingHeading(self, key, now):
        # The heading of the key's hit that came within _PAIRING_TIME before it; None.
        kept = self._pendingHeadings.pop(key, None)
        if kept is None or now - kept[0] > _PAIRING_TIME:
            return None
        return kept[1]


class Tracer(object):
    # A shell in flight as its tracer tells it (PlayerAvatar.showTracer: where it starts, its velocity, Math.Vector3 in
    # the world, and gravity), and when and where it ended (PlayerAvatar.stopTracer, explodeProjectile), None before.
    __slots__ = ('shotID', 'time', 'start', 'velocity', 'gravity', 'endTime', 'endPoint')

    def __init__(self, shotID, time, start, velocity, gravity):
        self.shotID = shotID
        self.time = time
        self.start = start
        self.velocity = velocity
        self.gravity = gravity
        self.endTime = None
        self.endPoint = None

    def _flight(self, point):
        # Seconds the shell flies to above the world point: its horizontal velocity stays; None when it flies straight
        # up or down.
        flat = math.hypot(self.velocity.x, self.velocity.z)
        if flat < 1e-3:
            return None
        return math.hypot(point.x - self.start.x, point.z - self.start.z) / flat

    def velocityAt(self, point):
        # The shell's velocity where its way passes the world point: gravity bends it down; None.
        flight = self._flight(point)
        if flight is None:
            return None
        return Math.Vector3(self.velocity.x, self.velocity.y - self.gravity * flight, self.velocity.z)

    def missOf(self, point):
        # Metres the shell's way passes the world point by; None.
        flight = self._flight(point)
        if flight is None:
            return None
        position = self.start + self.velocity * flight - Math.Vector3(0.0, self.gravity * flight * flight * 0.5, 0.0)
        return (point - position).length


class Tracers(object):
    # The shells in flight by shooter: their tracers.

    def __init__(self):
        # {shooter id: [Tracer]}
        self._tracers = {}

    def reset(self):
        self._tracers = {}

    def add(self, shooterID, shotID, now, start, velocity, gravity):
        # A tracer (start and velocity: Math.Vector3); those older than _TRACER_TIME are dropped.
        for otherID in list(self._tracers):
            tracers = [tracer for tracer in self._tracers[otherID] if now - tracer.time <= _TRACER_TIME]
            if tracers:
                self._tracers[otherID] = tracers
            else:
                del self._tracers[otherID]
        self._tracers.setdefault(shooterID, []).append(Tracer(shotID, now, start, velocity, gravity))

    def end(self, shotID, now, point):
        # The tracer's shell ended (it hit, burst or flew out of the client's sight): when and where, in the world.
        for tracers in self._tracers.values():
            for tracer in tracers:
                if tracer.shotID == shotID and tracer.endTime is None:
                    tracer.endTime, tracer.endPoint = now, point
                    return

    def forHit(self, shooterID, now, point):
        # The shooter's tracer of the shell that hit the world point (the hit point, a splash's center): the one that
        # ended within _TRACER_END_TIME before, nearest the point, within _TRACER_END_MISS (the server ends the shell
        # just before it tells the hit, in the same frame mostly); else the one still in flight whose way passes the
        # point nearest, within _TRACER_MISS; None.
        tracers = self._tracers.get(shooterID, ())
        ended = [((tracer.endPoint - point).length, tracer) for tracer in tracers
                 if tracer.endTime is not None and now - tracer.endTime <= _TRACER_END_TIME]
        ended = [item for item in ended if item[0] <= _TRACER_END_MISS]
        if ended:
            return min(ended, key=lambda item: item[0])[1]
        flying = [(tracer.missOf(point), tracer) for tracer in tracers if tracer.endTime is None]
        flying = [item for item in flying if item[0] is not None and item[0] <= _TRACER_MISS]
        return min(flying, key=lambda item: item[0])[1] if flying else None


def _direction(value):
    # A Math.Vector3 as a unit direction (x, y, z) to _DIRECTION_DECIMALS; () for none.
    if value is None or value.length < 1e-6:
        return ()
    direction = Math.Vector3(value.x, value.y, value.z)
    direction.normalise()
    return tuple(round(item, _DIRECTION_DECIMALS) for item in (direction.x, direction.y, direction.z))


def hitPointInWorld(matrix, point):
    # The middle of the point's way through the armor (HitPoint) in the world: Math.Vector3. matrix: the part's world
    # matrix (Math.Matrix).
    return matrix.applyPoint((Math.Vector3(*point.start) + Math.Vector3(*point.end)) * 0.5)


def armorWay(matrix, point):
    # The point's way through the armor (HitPoint) in the world: Math.Vector3. matrix: the part's world matrix.
    return matrix.applyVector(Math.Vector3(*point.end) - Math.Vector3(*point.start))


def yawDirection(yaw):
    # The world direction of a heading (radians, as Math.Matrix.yaw: 0 along +z, turning towards +x): Math.Vector3.
    return Math.Vector3(math.sin(yaw), 0.0, math.cos(yaw))


def shotDirection(tracer, matrix, point):
    # The shell's direction at the point (HitPoint) in the point's part space, from its tracer; () without one.
    # matrix: the part's world matrix (Math.Matrix).
    velocity = tracer.velocityAt(hitPointInWorld(matrix, point)) if tracer is not None else None
    if velocity is None:
        return ()
    inverse = Math.Matrix(matrix)
    inverse.invert()
    return _direction(inverse.applyVector(velocity))


def shotStart(tracer):
    # Where the shell was fired, in the world: (x, y, z), its tracer's start; None without a tracer.
    return vector(tracer.start) if tracer is not None else None


def shotVector(tracer, hitDirection=None):
    # The shell's direction when it was fired, in the world: (x, y, z), its tracer's start velocity. Without a tracer
    # only its horizontal direction is known, the same all its way (gravity pulls it down only): from a direction at
    # the hit (hitDirection, Math.Vector3: the way through the armor, the hit's heading), height 0. None.
    if tracer is not None:
        return _direction(tracer.velocity) or None
    if hitDirection is None:
        return None
    return _direction(Math.Vector3(hitDirection.x, 0.0, hitDirection.z)) or None
