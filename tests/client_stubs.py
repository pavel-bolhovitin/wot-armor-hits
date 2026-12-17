# -*- coding: utf-8 -*-
"""Stubs of the client's modules: just enough for game/; the recordings have the real client."""
from __future__ import absolute_import, division, print_function

import sys
import types
from collections import namedtuple

MODULES = ('Avatar', 'BattleReplay', 'BigWorld', 'Math', 'OwnVehicleBase', 'PlayerEvents',
           'Vehicle', 'VehicleEffects', 'chat_shared', 'constants', 'gun_rotation_shared',
           'helpers', 'messenger', 'messenger.proto', 'messenger.proto.events', 'skeletons',
           'skeletons.gui', 'skeletons.gui.battle_session')


class Event(list):
    """common/Event.py: an error of a listener goes on to the caller."""

    def __call__(self, *args, **kwargs):
        for delegate in self[:]:
            delegate(*args, **kwargs)

    def __iadd__(self, delegate):
        self.append(delegate)
        return self

    def __isub__(self, delegate):
        if delegate in self:
            self.remove(delegate)
        return self


class FixedDict(object):
    """A FIXED_DICT of the entity definitions: fields by attribute and by key, not a dict."""

    def __init__(self, **fields):
        self._names = sorted(fields)
        self.__dict__.update(fields)

    def keys(self):
        return self._names

    def __getitem__(self, name):
        return getattr(self, name)


class Array(object):
    """An ARRAY of the entity definitions: a sequence, not a list."""

    def __init__(self, *items):
        self._items = items

    def __len__(self):
        return len(self._items)

    def __getitem__(self, index):
        return self._items[index]


class Vector2(tuple):
    pass


class Vector3(tuple):
    def __new__(cls, x, y, z):
        return tuple.__new__(cls, (x, y, z))


class Vector4(tuple):
    pass


Rotation = namedtuple('Rotation', 'pitch yaw roll')


class Matrix(object):
    def __init__(self, source):
        self.pitch, self.yaw, self.roll = source


class Vehicle(object):
    def __init__(self, vehicle_id, descriptor=None):
        self.id = vehicle_id
        self.isStarted = True
        self.typeDescriptor = descriptor
        self.position = Vector3(102.4, 8.1, -33.0)
        self.pitch, self.yaw, self.roll = 0.02, 1.571, 0.0
        self.health = 1450
        self.isCrewActive = 1
        self.gunAnglesPacked = 36647
        self.publicInfo = FixedDict(maxHealth=1650)
        self.appearance = types.ModuleType('appearance')
        self.appearance.collisions = Collisions()
        self.dynamicComponents = {}
        self.calls = []

    def isAlive(self):
        return self.isCrewActive and self.health > 0

    def showDamageFromShot(self, *args):
        self.calls.append(('showDamageFromShot', args))
        return 'client'

    def showDamageFromExplosion(self, *args):
        self.calls.append(('showDamageFromExplosion', args))


class OwnVehicleBase(object):
    def __init__(self, entity):
        self.entity = entity

    def onBattleEvents(self, battleEvents):
        pass

    def showOwnVehicleHitDirection(self, data):
        pass

    def update_vehicleAmmoList(self, ammoList):
        pass

    def update_vehicleDamageInfoList(self, damageInfoList):
        pass


class PlayerAvatar(object):
    def __init__(self, arena, vehicle_id):
        self.id = 5000
        self.arena = arena
        self.arenaUniqueID = 3112245891209364
        self.arenaTypeID = 1245
        self.arenaGuiType = 1
        self.playerVehicleID = vehicle_id

    def showShotResults(self, results):
        pass

    def showOtherVehicleDamagedDevices(self, vehicleID, damagedExtras, destroyedExtras):
        pass

    def resetVehicleAmmo(self, *args):
        pass


class Collisions(object):
    maxStaticPartIndex = 3

    def getParentPartIndex(self, part_index):
        return 0


class DamageFromShotDecoder(object):
    """A stub point is the tuple the client's decoder returns, or None."""

    @staticmethod
    def parseHitPoint(point, collisions):
        return point['decoded']


def hit_point(part_index=1):
    """A point of showDamageFromShot; None for one that cannot be decoded."""
    decoded = None
    if part_index is not None:
        start, end = Vector3(0.1, 1.2, 2.3), Vector3(0.1, 1.1, 2.1)
        decoded = (part_index, 4, start, end, 4, 0, 100.0)
    return FixedDict(networkID=0, segment=1, params=2, decoded=decoded)


class Descriptor(object):
    def __init__(self, compact_descriptor):
        self._compact_descriptor = compact_descriptor
        self.gun = types.ModuleType('gun')
        self.gun.pitchLimits = {'absolute': (-0.349, 0.1396)}

    def makeCompactDescr(self):
        return self._compact_descriptor


class Arena(object):
    def __init__(self):
        self.vehicles = {}
        self.positions = {}
        self.onPeriodChange = Event()
        self.onNewVehicleListReceived = Event()
        self.onVehicleAdded = Event()
        self.onVehicleUpdated = Event()


class ArenaDataProvider(object):
    """Every player is in the platoon with the number of the client.platoons."""

    def __init__(self, platoons):
        self._platoons = platoons

    def getVehicleInfo(self, vehicle_id):
        return FixedDict(squadIndex=self._platoons.get(vehicle_id, 0))


class ArenaPeriod(object):
    IDLE, WAITING, PREBATTLE, BATTLE, AFTERBATTLE = range(5)


class ArenaGuiType(object):
    RANDOM = 1
    TRAINING = 2
    EPIC_BATTLE = 21
    FORT_RUSH = 103


class MessageType(object):
    def __init__(self, index):
        self._index = index

    def index(self):
        return self._index


Message = namedtuple('Message', 'type data')
BATTLE_RESULTS = 7


def _decode_gun_angles(code, pitch_limits):
    # common/gun_rotation_shared.py.
    pi, (low, high) = 3.141592653589793, pitch_limits
    return pi * 2.0 * (code >> 6 & 1023) / 1024 - pi, low + (code & 63) / 63 * (high - low)


def install():
    """Put the stubs into sys.modules."""
    for name in MODULES:
        module = sys.modules[name] = types.ModuleType(name)
        parent, _, child = name.rpartition('.')
        if parent:
            setattr(sys.modules[parent], child, module)
    modules = sys.modules
    modules['Avatar'].PlayerAvatar = PlayerAvatar
    modules['Vehicle'].Vehicle = Vehicle
    modules['OwnVehicleBase'].OwnVehicleBase = OwnVehicleBase
    modules['VehicleEffects'].DamageFromShotDecoder = DamageFromShotDecoder
    modules['gun_rotation_shared'].decodeGunAngles = _decode_gun_angles
    for vector in (Vector2, Vector3, Vector4, Matrix):
        setattr(modules['Math'], vector.__name__, vector)
    modules['constants'].ARENA_PERIOD = ArenaPeriod
    modules['constants'].ARENA_GUI_TYPE = ArenaGuiType
    modules['constants'].VEHICLE_HIT_FLAGS = types.ModuleType('VEHICLE_HIT_FLAGS')
    modules['constants'].VEHICLE_HIT_FLAGS.VEHICLE_WAS_DEAD_BEFORE_ATTACK = 2
    modules['constants'].CURRENT_REALM = 'EU'
    modules['chat_shared'].SYS_MESSAGE_TYPE = types.ModuleType('SYS_MESSAGE_TYPE')
    modules['chat_shared'].SYS_MESSAGE_TYPE.battleResults = MessageType(BATTLE_RESULTS)
    modules['helpers'].getClientVersion = lambda: 'v.2.4.2.1 #1011'
    modules['helpers'].dependency = types.ModuleType('dependency')
    modules['skeletons.gui.battle_session'].IBattleSessionProvider = object
    modules['PlayerEvents'].g_playerEvents = types.ModuleType('g_playerEvents')
    messenger_events = types.ModuleType('g_messengerEvents')
    messenger_events.serviceChannel = types.ModuleType('serviceChannel')
    modules['messenger.proto.events'].g_messengerEvents = messenger_events
    Client()


class Client(object):
    """The client at one moment; making one puts its state into the stub modules."""

    RECORDER, ENEMY, ALLY = 7, 12, 15

    def __init__(self):
        self.platoons = {self.ENEMY: 1}
        self.server_time = 100.0
        self.is_replay = False
        self.arena = Arena()
        self.descriptors = {
            self.RECORDER: Descriptor(b'\x01\x14\x01'),
            self.ENEMY: Descriptor(b'\x11\x05\x01'),
            self.ALLY: Descriptor(b'\x21\x06\x01'),
        }
        self.entities = {
            self.RECORDER: Vehicle(self.RECORDER, self.descriptors[self.RECORDER]),
            self.ENEMY: Vehicle(self.ENEMY, self.descriptors[self.ENEMY]),
        }
        for vehicle_id, name, team in ((self.RECORDER, 'Recorder', 1), (self.ENEMY, 'Враг', 2),
                                       (self.ALLY, 'Ally', 1)):
            self.arena.vehicles[vehicle_id] = {
                'name': name, 'clanAbbrev': '', 'team': team, 'isAlive': 1, 'maxHealth': 1650,
                'vehicleType': self.descriptors[vehicle_id]}
        self.arena.positions[self.ALLY] = (240.0, 0, 115.5)
        self.avatar = PlayerAvatar(self.arena, self.RECORDER)
        self.own_vehicle = OwnVehicleBase(self.entities[self.RECORDER])

        big_world = sys.modules['BigWorld']
        big_world.player = lambda: self.avatar
        big_world.entities = self.entities
        big_world.serverTime = lambda: self.server_time
        big_world.camera = lambda: FixedDict(invViewMatrix=(0.12, 1.45, 0.0))
        sys.modules['BattleReplay'].isPlaying = lambda: self.is_replay
        session = FixedDict(getArenaDP=lambda: ArenaDataProvider(self.platoons))
        sys.modules['helpers'].dependency.instance = lambda interface: session
        self.player_events = sys.modules['PlayerEvents'].g_playerEvents
        for name in ('onAvatarReady', 'onRoundFinished', 'onAvatarBecomeNonPlayer',
                     'onAccountShowGUI'):
            setattr(self.player_events, name, Event())
        messenger_events = sys.modules['messenger.proto.events'].g_messengerEvents
        self.service_channel = messenger_events.serviceChannel
        self.service_channel.onChatMessageReceived = Event()

    @property
    def recorder(self):
        return self.entities[self.RECORDER]

    @property
    def enemy(self):
        return self.entities[self.ENEMY]

    def shoot(self, target, attacker_id, *points):
        """The server tells a shell hit the target; a destroyed one takes no damage."""
        damage = 240 if target.isAlive() else 0
        return target.showDamageFromShot(
            attacker_id, Array(*points), 3, 0, damage, 1, 0, 950.0, 0)

    def explode(self, target, attacker_id):
        """The server tells a shell burst near the target; a destroyed one takes no damage."""
        damage = 60 if target.isAlive() else 0
        target.showDamageFromExplosion(attacker_id, Vector3(101.9, 8.0, -31.5), 5, damage, 1, 0)

    def send_results(self, is_winner, arena_unique_id=None):
        """The server sends the battle results into the service channel."""
        data = {'arenaUniqueID': arena_unique_id or self.avatar.arenaUniqueID,
                'isWinner': is_winner, 'credits': 100500}
        self.service_channel.onChatMessageReceived(1, Message(BATTLE_RESULTS, data))

    def play_battle(self):
        """A whole battle, with a call of every method the mod listens to."""
        events, arena, own = self.player_events, self.arena, self.own_vehicle
        events.onAccountShowGUI({})
        own.update_vehicleAmmoList(Array())
        events.onAvatarReady()
        arena.onPeriodChange(ArenaPeriod.PREBATTLE, 120.0, 30.0, None)
        self.server_time = 120.2
        arena.onPeriodChange(ArenaPeriod.BATTLE, 1020.0, 900.0, None)
        own.update_vehicleAmmoList(Array(FixedDict(
            compactDescr=1290, quantity=29, quantityInClip=1, previousStage=0, endTime=0.0,
            totalTime=-1, index=0)))
        self.server_time = 301.52
        self.shoot(self.recorder, self.ENEMY, hit_point(), hit_point(5), hit_point(None))
        own.onBattleEvents(Array(FixedDict(
            eventType=10, targetID=self.ENEMY, details=2243011773726992, count=1)))
        own.showOwnVehicleHitDirection(FixedDict(
            hitDirYaw=-1.8, attackerID=self.ENEMY, damage=240, crits=0, isBlocked=0, isShellHE=0,
            damagedID=self.RECORDER, attackReasonID=0))
        own.update_vehicleDamageInfoList(Array(FixedDict(
            extraIndex=167, damageIndex=4, entityID=self.ENEMY, equipmentID=0, damageExtIndex=0)))
        self.server_time = 302.4
        self.shoot(self.enemy, self.RECORDER, hit_point())
        self.avatar.showShotResults(Array(FixedDict(
            vehicleID=self.ENEMY, hitFlags=1048848, gunInstallationIndex=0)))
        self.avatar.showOtherVehicleDamagedDevices(self.ENEMY, Array(64, 66), Array())
        self.server_time = 315.08
        self.explode(self.recorder, self.ENEMY)
        self.platoons[self.ALLY] = 2
        arena.onVehicleUpdated(self.ALLY)
        self.server_time = 545.5
        arena.onPeriodChange(ArenaPeriod.AFTERBATTLE, 575.3, 30.0, None)
        events.onRoundFinished(1, 1)
        events.onAvatarBecomeNonPlayer()
        self.send_results(1)
