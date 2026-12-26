# -*- coding: utf-8 -*-
"""Stubs of the client's modules: just enough for game/ and ui/.

The recordings have the real client.
"""
from __future__ import absolute_import, division, print_function

import math
import sys
import time
import types
from collections import namedtuple
from contextlib import contextmanager

# The client's module of the armor page's penetration chance.
PENETRATION_UTILS = 'gui.impl.lobby.vehicle_hub.sub_presenters.armor.penetration_utils'
# Its modules of the armor tooltip.
ARMOR_TOOLTIP = 'gui.impl.lobby.vehicle_hub.sub_presenters.armor.armor_tooltip'
ARMOR_UTILS = 'gui.impl.lobby.vehicle_hub.sub_presenters.armor.utils'
MODULES = ('ArenaType', 'Avatar', 'BattleReplay', 'BigWorld', 'CGF', 'CurrentVehicle', 'Math',
           'DebugDrawer', 'GUI',
           'OwnVehicleBase', 'PlayerEvents', 'ResMgr', 'Vehicle', 'VehicleEffects',
           'cgf_components', 'cgf_components.armor_inspector_component',
           'cgf_components.hangar_camera_manager', 'chat_shared', 'constants',
           'frameworks', 'frameworks.wulf', 'gui', 'gui.SystemMessages', 'gui.Scaleform',
           'gui.Scaleform.framework',
           'gui.Scaleform.framework.entities', 'gui.Scaleform.framework.entities.View',
           'gui.app_loader', 'gui.app_loader.settings', 'gui.battle_control',
           'gui.hangar_cameras',
           'gui.hangar_cameras.hangar_camera_common', 'gui.hangar_vehicle_appearance',
           'gui.battle_control.vehicle_getter', 'gui.Scaleform.genConsts',
           'gui.Scaleform.genConsts.TOOLTIPS_CONSTANTS', 'gui.shared.gui_items',
           'gui.shared.gui_items.Vehicle', 'gui.shared.utils', 'gui.shared.utils.functions',
           'gui.impl', 'gui.impl.backport', 'gui.impl.gen',
           'gui.impl.lobby.common.view_wrappers',
           PENETRATION_UTILS, ARMOR_TOOLTIP, ARMOR_UTILS, 'gui.impl.pub',
           'gui.impl.pub.view_component',
           'gui.lobby_state_machine', 'gui.lobby_state_machine.states', 'gui.shared',
           'gui.shared.events', 'gui.shared.notifications', 'gun_rotation_shared', 'helpers',
           'helpers.collisions', 'helpers.i18n', 'helpers_common', 'items', 'items.components',
           'items.components.component_constants', 'shared_utils', 'shared_utils.vehicle_utils',
           'items.vehicles', 'messenger', 'messenger.proto', 'messenger.proto.events', 'skeletons',
           'skeletons.gui', 'skeletons.gui.app_loader', 'skeletons.gui.battle_session',
           'skeletons.gui.customization', 'skeletons.gui.game_control', 'skeletons.gui.impl',
           'skeletons.gui.shared',
           'skeletons.gui.shared.utils', 'skeletons.account_helpers',
           'skeletons.account_helpers.settings_core')
# The modules ui/ imports by name when it starts: the footers of the hangars, the optional mods.
FOOTERS = (
    ('gui.impl.lobby.page.lobby_footer', 'LobbyFooter'),
    ('comp7.gui.impl.lobby.page.lobby_footer', 'Comp7LobbyFooter'),
    ('comp7_light.gui.impl.lobby.page.lobby_footer', 'Comp7LightLobbyFooter'),
    ('last_stand.gui.impl.lobby.page.ls_lobby_footer', 'LSLobbyFooter'),
    ('battle_royale.gui.Scaleform.daapi.view.lobby.footer.battle_royale_lobby_footer',
     'BattleRoyaleLobbyFooter'),
)
GF_MOD_INJECT, MODS_LIST_API = 'openwg_gameface', 'gui.modsListApi'
# The vehicle types the client knows: (intCD, name, short name, class). The first three are the
# descriptors of tests/fakes.py, HEAVY, MEDIUM, LIGHT; LIGHT is a maps training dummy of the
# fourth; the last is the descriptor SPG.
VEHICLE_TYPES = ((5121, 'ussr:R04_T-34', 'T-34', 'mediumTank'),
                 (1297, 'germany:G04_PzVI_Tiger_I', 'Tiger I', 'heavyTank'),
                 (1569, 'usa:A01_T1_Cunningham_MapsTraining_Dummy_LT_1', 'Light Tank',
                  'lightTank'),
                 (1585, 'usa:A01_T1_Cunningham', 'T1 Cunningham', 'lightTank'),
                 (1841, 'china:Ch_Test_SPG', 'Test SPG', 'SPG'))
# The client's SHELL_TYPES_LIST: the shell kinds by their index.
SHELL_TYPES_LIST = ('HOLLOW_CHARGE', 'HIGH_EXPLOSIVE', 'ARMOR_PIERCING', 'ARMOR_PIERCING_HE',
                    'ARMOR_PIERCING_CR', 'SMOKE')
# The shells the client knows: {compact descriptor: (kind, the index of SHELL_TYPES_LIST;
# premium; caliber)}; 251 is a consumable.
SHELLS = {1290: (2, False, 85.0), 1546: (2, True, 85.0), 1034: (1, False, 152.0),
          1802: (0, True, 105.0)}
CONSUMABLE = 251
# The shells of the gun of each vehicle descriptor of tests/fakes.py: HEAVY has a standard and a
# premium armor piercing shell, MEDIUM a standard armor piercing and a high explosive one.
GUN_SHELLS = {'011401': (1290, 1546, 1034), '110501': (1290, 1034, 1802),
              '210601': (1290,), '310701': (1034,)}
# The names of the extras of each vehicle (damage_infos[].extra_index is 167 in records.py).
EXTRAS = {1: 'leftTrack0Health', 2: 'rightTrack1Health', 3: 'loader2Health', 4: 'wheel3Health',
          5: 'gunHealth', 6: 'fire', 167: 'engineHealth'}
# The icons of the battle atlas: {name: (x, y, width, height)}.
ATLAS = {'%s_%s' % (class_tag, side): (100 * column, 1000 + 50 * row, 40, 50)
         for column, class_tag in enumerate(
             ('lightTank', 'mediumTank', 'heavyTank', 'AT-SPG', 'SPG'))
         for row, side in enumerate(('ally_green', 'enemy_red', 'squadman_gold'))}
ATLAS['PersonalArrowEntry'] = (3883, 227, 188, 226)
CLIENT_TEXTS = {'#event_boards:summary/result/win': 'Victory',
                '#event_boards:summary/result/loss': 'Defeat',
                '#event_boards:summary/result/draw': 'Draw',
                '#menu:carousel_tank_filter/all': 'All',
                '#battle_results:common/tooltip/damage/header': 'Damage',
                '#ingame_gui:hitMarker/blocked': 'Blocked',
                '#ingame_gui:hitMarker/ricochet': 'Ricochet',
                '#armor_inspector:armorValues/title/no_damage': 'No damage',
                '#ingame_gui:damageLog/shellType/ARMOR_PIERCING': 'AP',
                '#ingame_gui:damageLog/shellType/HIGH_EXPLOSIVE': 'HE',
                '#ingame_gui:damageLog/shellType/HOLLOW_CHARGE': 'HEAT',
                '#item_types:shell/kinds/ARMOR_PIERCING': 'Armor-piercing',
                '#item_types:shell/kinds/HIGH_EXPLOSIVE': 'High-explosive',
                '#item_types:shell/kinds/HOLLOW_CHARGE': 'HEAT',
                '#battle_results:common/tooltip/crits/header': 'Critical damage',
                '#item_types:gun/name': 'Gun',
                '#ingame_gui:efficiencyRibbons/zoneFire': 'Fire',
                '#death_cam:marker/paramName/deathReason/detonation': 'Ammo Rack Exploded!',
                '#death_cam:marker/paramName/shellDamageBasic':
                    'Average Damage {colorTagOpen}(HP){colorTagClose}',
                '#death_cam:marker/paramName/shellPenetrationEffective':
                    'Penetration {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/shellPenetrationBasic':
                    'Average Penetration {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/damageDistanceModifier':
                    'Distance Modifier {colorTagOpen}(HP){colorTagClose}',
                '#death_cam:marker/paramName/armorRelative':
                    'Armor {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/armorNominal':
                    'Nominal Armor {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/shellArmorAngleGain':
                    'Armor Gain by Slope {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/angleRicochet': 'Ricochet Angle',
                '#death_cam:marker/paramName/is3CaliberRuleApplied': '3-Caliber Rule',
                '#death_cam:marker/paramName/shellCaliber':
                    'Caliber {colorTagOpen}(mm){colorTagClose}',
                '#death_cam:marker/paramName/shootDistance':
                    'Distance {colorTagOpen}(m){colorTagClose}',
                '#armor_inspector:armorValues/title/penetration': 'Penetration chance',
                '#armor_inspector:tooltip/minor/angle/header': 'Hit angle',
                '#armor_inspector:tooltip/armor/part/hull': 'Hull',
                '#armor_inspector:tooltip/armor/part/chassis': 'Chassis',
                '#settings:title': 'Settings',
                '#clans:clanInvitesWindow/table/showMore': 'Show More',
                '#settings:game/fieldset/headerMinimap': 'Minimap',
                '#settings:colorSettings/view/resetBtn': 'Reset',
                '#armor_inspector:menu/header': 'Overlay type',
                '#armor_inspector:menu/no_armor': 'No overlay',
                '#armor_inspector:menu/nominal': 'Nominal armor',
                '#armor_inspector:menu/penetration': 'Penetration chance',
                '#messenger:messenger/contacts/view/manageGroup/deleteGroup/btnOk/Label':
                    'Delete',
                '#messenger:messenger/contacts/view/manageGroup/deleteGroup/btnCancel/Label':
                    'Cancel'}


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
    """Math.Vector2(x, y) or Math.Vector2(vector)."""

    def __new__(cls, *args):
        return tuple.__new__(cls, args[0] if len(args) == 1 else args)


class Vector3(tuple):
    """Math.Vector3(x, y, z) or Math.Vector3(vector): a vector of the scene; the yaw and the
    pitch of its direction as BigWorld counts them (a positive pitch points down)."""

    def __new__(cls, *args):
        return tuple.__new__(cls, (float(value) for value in (args[0] if len(args) == 1
                                                              else args)))

    x = property(lambda self: self[0])
    y = property(lambda self: self[1])
    z = property(lambda self: self[2])

    def __add__(self, other):
        return Vector3(*(a + b for a, b in zip(self, other)))

    def __sub__(self, other):
        return Vector3(*(a - b for a, b in zip(self, other)))

    def __mul__(self, factor):
        return Vector3(*(a * factor for a in self))

    def dot(self, other):
        return sum(a * b for a, b in zip(self, other))

    @property
    def length(self):
        return math.sqrt(self.dot(self))

    @property
    def yaw(self):
        return math.atan2(self.x, self.z)

    @property
    def pitch(self):
        return -math.asin(self.y / self.length)


class Vector4(tuple):
    pass


Rotation = namedtuple('Rotation', 'pitch yaw roll')


class Matrix(object):
    """Math.Matrix() or Math.Matrix(matrix or node): a rotation and a translation, as BigWorld
    has them: setRotateYPR turns (0, 0, 1) to the direction of the yaw and the pitch."""

    def __init__(self, source=None):
        self._rows = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        self._translation = Vector3(0.0, 0.0, 0.0)
        if source is not None:
            self._rows = [list(row) for row in source._rows]
            self._translation = source._translation

    def setRotateYPR(self, angles):
        yaw, pitch, roll = angles
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)
        turns = ([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]],
                 [[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]],
                 [[cr, -sr, 0.0], [sr, cr, 0.0], [0.0, 0.0, 1.0]])
        rows = turns[0]
        for turn in turns[1:]:
            rows = [[sum(rows[i][k] * turn[k][j] for k in range(3)) for j in range(3)]
                    for i in range(3)]
        self._rows = rows

    def setScale(self, scale):
        self._rows = [[scale[i] if i == j else 0.0 for j in range(3)] for i in range(3)]

    def preMultiply(self, other):
        translation = self.applyPoint(other._translation)
        self._rows = [[sum(self._rows[i][k] * other._rows[k][j] for k in range(3))
                       for j in range(3)] for i in range(3)]
        self._translation = translation

    def _get_translation(self):
        return self._translation

    def _set_translation(self, value):
        self._translation = Vector3(value)

    translation = property(_get_translation, _set_translation)

    def applyVector(self, vector):
        return Vector3(*(sum(row[k] * vector[k] for k in range(3)) for row in self._rows))

    def applyPoint(self, point):
        return self.applyVector(point) + self._translation

    def invert(self):
        self._rows = [[self._rows[j][i] for j in range(3)] for i in range(3)]
        self._translation = self.applyVector(self._translation) * -1.0

    @property
    def yaw(self):
        return self.applyVector((0.0, 0.0, 1.0)).yaw

    @property
    def pitch(self):
        return self.applyVector((0.0, 0.0, 1.0)).pitch


def turned(yaw, pitch, translation=(0.0, 0.0, 0.0)):
    """A Math.Matrix turned to the yaw and the pitch, moved by the translation."""
    matrix = Matrix()
    matrix.setRotateYPR((yaw, pitch, 0.0))
    matrix.translation = translation
    return matrix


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

    def onHealthChanged(self, newHealth, oldHealth, attackerID, attackReasonID,
                        attackReasonExtID):
        self.health = newHealth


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


class BattleFieldCtrl(object):
    """The health of the vehicles: the largest one until the client is told another."""

    def __init__(self, arena):
        self._arena = arena
        self._health = {vehicle_id: [info['maxHealth'], info['maxHealth']]
                        for vehicle_id, info in arena.vehicles.items()}

    def getVehicleHealthInfo(self, vehicleID):
        # The client keeps the health of the vehicles alive only.
        return self._health.get(vehicleID) if self._arena.vehicles[vehicleID]['isAlive'] else None

    def setVehicleHealth(self, vehicleID, newHealth):
        self._health[vehicleID][0] = newHealth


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


class Resource(object):
    """gui.impl.gen.R: an attribute is a resource under this one, a call its id (here its name)."""

    def __init__(self, name='R'):
        self._name = name

    def __getattr__(self, name):
        return Resource(self._name + '.' + name)

    def __call__(self):
        return self._name


class ModelArray(list):
    """frameworks.wulf.Array: the view models of an array property."""

    def addViewModel(self, model):
        self.append(model)

    def clear(self):
        del self[:]

    def invalidate(self):
        pass


def atlas_items():
    """The items of the battle atlas's file (ResMgr.DataSection), the names with spaces round."""
    items = []
    for name, place in ATLAS.items():
        numbers = dict(zip(('x', 'y', 'width', 'height'), place))
        items.append(FixedDict(readString=lambda _, name=name: ' %s ' % name,
                               readInt=numbers.__getitem__))
    return items


class ViewModel(object):
    """frameworks.wulf.ViewModel: the values of the properties by their index."""

    def __init__(self, properties=0, commands=0):
        self.values = []
        self.names = []
        self._initialize()

    def _initialize(self):
        pass

    def _addProperty(self, name, value):
        self.names.append(name)
        self.values.append(value)

    _addStringProperty = _addArrayProperty = _addViewModelProperty = _addProperty
    _addBoolProperty = _addNumberProperty = _addRealProperty = _addProperty

    def _addCommand(self, name):
        return Event()

    def _setString(self, index, value):
        self.values[index] = value

    _setBool = _setNumber = _setReal = _setString

    def _getArray(self, index):
        return self.values[index]

    _getViewModel = _getArray

    def fields(self):
        """{property: value} as the page reads them."""
        return dict(zip(self.names, self.values))

    @contextmanager
    def transaction(self):
        yield self


class ViewComponent(object):
    """gui.impl.pub.view_component.ViewComponent."""

    def __init__(self, layoutID=None, model=ViewModel):
        self.layout_id = layoutID
        self._model = model()

    def getViewModel(self):
        return self._model

    def _getEvents(self):
        return ()

    def _onLoading(self, *args, **kwargs):
        pass

    def createToolTip(self, event):
        return 'simple tooltip'

    def load(self):
        """What the client does when the view loads."""
        for command, handler in self._getEvents():
            command += handler
        self._onLoading()


class WindowImpl(object):
    """gui.impl.pub.WindowImpl."""

    def __init__(self, content=None, wndFlags=None, layer=None):
        self.content = content
        self.layer = layer


class LobbyState(object):
    """A state of gui.lobby_state_machine.states."""

    STATE_ID = 'subLayer'

    def __init__(self, flags=0):
        self.flags = flags

    def _onEntered(self, event):
        pass

    def _onExited(self):
        pass

    @classmethod
    def parentOf(cls, child):
        child.STATE_ID = cls.STATE_ID + '/' + child.STATE_ID
        return child

    @classmethod
    def goTo(cls, **params):
        sys.modules['gui.lobby_state_machine.states'].went_to.append(cls.STATE_ID)

    def goBack(self):
        sys.modules['gui.lobby_state_machine.states'].went_back.append(self.STATE_ID)


class LobbyStateDescription(object):
    def __init__(self, title='', infos=()):
        self.title = title


ViewSettings = namedtuple('ViewSettings', 'alias clazz url layer event scope')


class EventBus(object):
    """gui.shared.g_eventBus: the listeners by the type of event and the scope; the events
    handled, (type, ctx, scope)."""

    def __init__(self):
        self.listeners = {}
        self.handled = []

    def addListener(self, eventType, listener, scope='default'):
        self.listeners.setdefault((eventType, scope), []).append(listener)

    def removeListener(self, eventType, listener, scope='default'):
        queue = self.listeners.get((eventType, scope), [])
        if listener in queue:
            queue.remove(listener)

    def handleEvent(self, event, scope='default'):
        self.handled.append((event.eventType, getattr(event, 'ctx', None), scope))
        for listener in list(self.listeners.get((event.eventType, scope), [])):
            listener(event)


class EntitiesFactory(object):
    """IGuiLoader.entitiesFactory: the Scaleform view settings by alias."""

    def __init__(self):
        self.settings = {}

    def getSettings(self, alias):
        return self.settings.get(alias)

    def addSettings(self, settings):
        self.settings[settings.alias] = settings


class StateMachine(object):
    """The lobby app's state machine: configure() calls its configurators."""

    def __init__(self):
        self.configurators = []
        self.states = []
        self.transitions = []

    def addStateConfigurator(self, configurator):
        self.configurators.append(configurator)

    def addTransitionConfigurator(self, configurator):
        self.configurators.append(configurator)

    def configure(self):
        for configurator in self.configurators:
            configurator(self)

    def addState(self, state):
        self.states.append(state)

    def getStateByCls(self, cls):
        return [state for state in self.states if type(state) is cls][0]

    def addNavigationTransitionFromParent(self, state):
        self.transitions.append(state)


class LobbyApp(object):
    def __init__(self):
        self.stateMachine = StateMachine()
        self.loaded = []

    def loadView(self, loadParams, **kwargs):
        """The client makes the window of the view's setting with the keyword arguments."""
        _create_view(loadParams, **kwargs)
        self.loaded.append((loadParams, kwargs))


def _create_view(settings, *args, **kwargs):
    # The client's view factory (gui/impl/gui_factories.py): its own arguments are not the view's.
    pass


class SharedEvent(object):
    """An event of gui.shared.events: its type and its data."""

    def __init__(self, eventType, ctx=None):
        self.eventType = eventType
        self.ctx = ctx or {}


class Camera(object):
    """BigWorld.camera(): the engine's current camera; its collisions (dynamic, static)."""

    def __init__(self):
        self.invViewMatrix = turned(1.45, 0.12)
        self.source = turned(2.0, -0.4)
        self.collisions = [True, True]

    def setDynamicCollisions(self, is_on):
        self.collisions[0] = is_on

    def enableCollisions(self, is_on):
        self.collisions[1] = is_on


class HangarCameraSystem(object):
    """cgf_components.hangar_camera_manager.HangarCameraSystem: the hangar's camera; the moves
    it was asked for."""

    def __init__(self):
        self.onCameraSwitched = Event()
        self._HangarCameraSystem__mouseMoveParams = FixedDict(
            pitchConstraints=Vector2(-1.4, -0.07))
        self.is_switching = False
        self.moves = []

    @property
    def pitch_limits(self):
        """The pitch limits of its mouse params."""
        return tuple(self._HangarCameraSystem__mouseMoveParams.pitchConstraints)

    def isCameraSwitching(self):
        return self.is_switching

    def moveCamera(self, **kwargs):
        self.moves.append(kwargs)

    def resetCameraTarget(self, duration=0):
        self.moves.append({'reset': duration})


def _push_message(text, type=None, priority=None):
    # SystemMessages.pushMessage: the message in the client's list, (text, type, priority).
    sys.modules['gui.SystemMessages'].messages.append((text, type, priority))


class ShellParams(str):
    """penetration_utils.ShellParams, equal to 'shell params <compact descriptor>'."""

    def __new__(cls, shell):
        params = str.__new__(cls, 'shell params %d' % shell.compactDescr)
        params.shellCaliber = shell.caliber
        params.shellCheckCaliberForRicochet = shell.kind in (
            'ARMOR_PIERCING', 'ARMOR_PIERCING_CR', 'ARMOR_PIERCING_HE')
        params.useHEShell = False
        return params


def _set_shell_params(shot, spaceID):
    # penetration_utils.setShellParamsFromVehicle: the shot set in the client's list, (its
    # shell's compact descriptor, the space id).
    sys.modules[PENETRATION_UTILS].shell_params.append((shot.shell.compactDescr, spaceID))
    return ShellParams(shot.shell)


class ArmorTooltipWindow(object):
    """armor_tooltip.ArmorTooltipWindow: the client's armor tooltip; what was done with it in
    order: ('move', x, y), ('update', overlay type, shell params, collisions), 'load',
    'destroy'."""

    def __init__(self, vehicleEntity):
        self.entity = vehicleEntity
        self.onStatusChanged = Event()
        self.done = []
        sys.modules[ARMOR_TOOLTIP].windows.append(self)

    def move(self, x, y):
        self.done.append(('move', x, y))

    def update(self, currentMode, shellParams, collisions):
        self.done.append(('update', currentMode, shellParams, collisions))

    def load(self):
        self.done.append('load')

    def destroy(self):
        self.done.append('destroy')
        self.onStatusChanged(5)


class Mouse(object):
    """The mouse: GUI.mcursor(); the vehicle under it (BigWorld.target()), the materials of the
    armor its ray meets there, None for a collision without one; the armor cursor on or off."""

    def __init__(self):
        self.inWindow = True
        self.inFocus = True
        self.pixels = (640, 361)
        self.target = None
        self.materials = ['hull']
        self.has_armor_cursor = False

    def set_armor_cursor(self, is_on):
        self.has_armor_cursor = is_on

    def collisions(self, entity):
        """armor utils.getCollisionsAtCursor."""
        return [FixedDict(matInfo=material) for material in self.materials]


# The materials of the armor by their names: (part, nominal armor, resulting armor, angle, spaced).
MATERIALS = {'hull': ('hull', 75.0, 79.4, 19.6, False),
             'roof': ('hull', 20.0, 60.0, 71.0, False),
             'track': ('chassis', 20.0, 25.0, 30.0, True)}


def _mat_info(entity, part, kind, is_wheeled):
    # vehicle_utils.getMatinfo: the MaterialInfo of the material's name; None for 'nothing'.
    if kind not in MATERIALS:
        return None
    _, armor, _, _, is_spaced = MATERIALS[kind]
    return FixedDict(kind=kind, armor=armor, mayRicochet=True, checkCaliberForRicochet=True,
                     vehicleDamageFactor=0.0 if is_spaced else 1.0)


def _materials_at_cursor(vehicleEntity, collisions, shellParams):
    # armor utils.getMaterialsAtCursor: the material of each collision.
    return [FixedDict(partName=part, nominalArmor=nominal, resArmor=resulting, viewAngle=angle,
                      isSpacedArmor=is_spaced, count=1)
            for part, nominal, resulting, angle, is_spaced in (
                MATERIALS[collision.matInfo.kind] for collision in collisions
                if collision.matInfo is not None)]


def _backport_tooltips():
    # view_wrappers.createBackportTooltipDecorator: the window is its data.
    content = Resource('R').views.common.tooltip_window.backport_tooltip_content

    def decorator(method):
        def wrapper(self, event):
            if event.contentID != content.BackportTooltipContent():
                return method(self, event)
            return self.getTooltipData(event)
        return wrapper
    return decorator


def _crew_with_indexes(crew_roles):
    # vehicle_getter.getCrewMainRolesWithIndexes.
    names = []
    for role in (roles[0] for roles in crew_roles):
        number = sum(name.startswith(role) for name in names) + 1
        names.append(role if role in ('commander', 'driver') else '%s%d' % (role, number))
    return names


def _player_marks(appearance):
    # The player's own marks of excellence of the vehicle type.
    return 3


class HangarVehicleAppearance(object):
    """gui.hangar_vehicle_appearance.HangarVehicleAppearance: a hangar vehicle's look; its
    method of the marks on the gun is the client's again for each test."""

    _getThisVehicleDossierInsigniaRank = _player_marks


class ArmorInspectorComponent(object):
    """cgf_components.armor_inspector_component.ArmorInspectorComponent: the armor overlay on a
    hangar vehicle."""

    def __init__(self):
        self.showProbability = False


class GameObject(object):
    """CGF.GameObject of a hangar vehicle: its components by class; the overlays put on it in
    order, showProbability of each one, 'off' when taken off."""

    def __init__(self):
        self.components = {}
        self.overlays = []

    def hasComponent(self, cls):
        return cls in self.components

    def assignComponent(self, component):
        assert type(component) not in self.components
        self.components[type(component)] = component
        self.overlays.append(component.showProbability)

    def findWrite(self, cls):
        return self.components.get(cls)

    def removeComponent(self, cls):
        del self.components[cls]
        self.overlays.append('off')


class TurretRotator(object):
    """A hangar vehicle's turret rotator: turns the turret at once."""

    def __init__(self, appearance):
        self._appearance = appearance

    def start(self, targetYaw, rotationTime):
        self._appearance.turret_yaw = targetYaw


class CompoundModel(object):
    """A hangar vehicle's model: the world matrices of its parts' nodes. The chassis and the
    hull at the origin; the turret 2 m up, turned by its yaw, the gun on it pitched."""

    def __init__(self, appearance):
        self._appearance = appearance

    def node(self, name):
        turret = turned(self._appearance.turret_yaw, 0.0, (0.0, 2.0, 0.0))
        if name == 'turret':
            return turret
        if name == 'Gun':
            return turned(self._appearance.turret_yaw, self._appearance.gun_pitch,
                          (0.0, 2.0, 0.0))
        return Matrix()


class HangarCollisions(object):
    """A hangar vehicle's collision model, loaded or not yet: a shell's way meets the armor in
    its middle, the armor's normal turned up and back."""

    def __init__(self):
        self.is_loaded = True
        # What a shell's line meets: (distance, cosine of the angle, material, part).
        self.met = [(2.5, 1.0, 'hull', 1)]

    def hasAttachment(self, part_index):
        return self.is_loaded

    def collideAllWorld(self, start, end):
        return self.met if self.is_loaded else None

    def getPartTransform(self, part_index):
        # A wheel 1 m to the side of the chassis, 2 m before it, turned back to front.
        return turned(math.pi, 0.0, (1.0, 0.0, 2.0))

    def collideLocal(self, part_index, start, end):
        return (end - start).length / 2.0, (start + end) * 0.5, Vector3(0.0, 0.6, -0.8), 0


class HangarAppearance(object):
    """A hangar vehicle's appearance: its game object, model, collisions; the turret's yaw and
    the gun's pitch it was turned to, 0.0 as the hangar has them."""

    def __init__(self):
        self.gameObject = GameObject()
        self.turret_yaw = 0.0
        self.gun_pitch = 0.0
        self.turretRotator = TurretRotator(self)
        self.compoundModel = CompoundModel(self)
        self.collisions = HangarCollisions()

    def rotateTurretForAnchor(self, anchorId, duration):
        self.turret_yaw = 0.0

    def rotateGunToDefault(self):
        self.gun_pitch = 0.0

    def rotateGunForAngle(self, gunPitchAngle):
        self.gun_pitch = gunPitchAngle


# The vehicle type (intCD) of the hangar's own vehicle.
OWN_TYPE_CD = 3329


def hangar_descriptor(type_cd):
    """A hangar vehicle's type descriptor: its type, a gun that turns, two pairs of tracks."""
    return FixedDict(type=FixedDict(compactDescr=type_cd, isWheeledVehicle=False), level=6,
                     gun=FixedDict(staticTurretYaw=None, staticPitch=None),
                     chassis=FixedDict(trackPairs=[None, None]))


class HangarVehicleEntity(object):
    """The hangar space's vehicle entity: whether its model is loaded, its type, its
    appearance, a new one each load."""

    def __init__(self):
        self.isVehicleLoaded = True
        self.typeDescriptor = hangar_descriptor(OWN_TYPE_CD)
        self.appearance = HangarAppearance()


class HangarSpace(object):
    """IHangarSpace: the vehicles it loaded in order: 'own', None (removed), ('preview', intCD,
    compact descriptor or None, outfit); the marks on the gun of each one when it loaded; the
    vehicle entity, the game objects of all the vehicles loaded, the own one first."""

    def __init__(self):
        self.spaceID = 3
        self.isModelLoaded = True
        self.onVehicleChangeStarted = Event()
        self.onVehicleChanged = Event()
        self.onSpaceDestroy = Event()
        self.onNotifyCursorOver3dScene = Event()
        self.onMouseEnter = Event()
        self.onMouseExit = Event()
        self.isCursorOver3DScene = False
        # The client's hangar space; who has the vehicle selectable.
        self.space = object()
        self.selectable_locks = []
        self.loaded = []
        self.marks = []
        self.vehicle_entity = HangarVehicleEntity()
        self.game_objects = [self.vehicle_entity.appearance.gameObject]

    def load(self, vehicle):
        self.isModelLoaded = False
        self.onVehicleChangeStarted()
        self.loaded.append(vehicle)
        self.marks.append(HangarVehicleAppearance()._getThisVehicleDossierInsigniaRank())
        self.vehicle_entity.isVehicleLoaded = vehicle is not None
        if vehicle is not None:
            self.vehicle_entity.typeDescriptor = hangar_descriptor(
                OWN_TYPE_CD if vehicle == 'own' else vehicle[1])
            self.vehicle_entity.appearance = HangarAppearance()
            self.game_objects.append(self.vehicle_entity.appearance.gameObject)
        self.isModelLoaded = True
        self.onVehicleChanged()

    def getVehicleEntity(self):
        return self.vehicle_entity

    def lockVehicleSelectable(self, consumer):
        self.selectable_locks.append(consumer)

    def unlockVehicleSelectable(self, consumer):
        self.selectable_locks.remove(consumer)

    @property
    def game_object(self):
        """The game object of the vehicle shown."""
        return self.vehicle_entity.appearance.gameObject

    def removeVehicle(self):
        self.load(None)

    def updatePreviewVehicle(self, item, outfit=None, showWaitingBg=True):
        self.load(('preview', item.intCD, item.strCD, outfit))


class PreviewVehicle(object):
    """CurrentVehicle.g_currentPreviewVehicle: the vehicle the hangar shows instead of its own.
    Taken by name when a module of the mod is imported: one for all clients."""

    def __init__(self):
        self.hangar_space = None
        self.item = None

    @property
    def intCD(self):
        return None if self.item is None else self.item.intCD

    def isPresent(self):
        return self.item is not None

    def selectVehicle(self, vehicleCD=None, vehicleStrCD=None, outfit=None, showWaitingBg=True):
        self.item = FixedDict(intCD=vehicleCD, strCD=vehicleStrCD)
        self.hangar_space.updatePreviewVehicle(self.item, outfit, showWaitingBg)

    def selectNoVehicle(self):
        self.item = None
        self.hangar_space.load('own')


class CurrentVehicle(object):
    """CurrentVehicle.g_currentVehicle: the hangar's own vehicle; one for all clients."""

    def __init__(self):
        self.hangar_space = None

    def refreshModel(self):
        self.hangar_space.load('own')


class Footer(object):
    """A footer of the hangar: the views of its children by layout."""

    def __init__(self):
        self.children = {}

    def _initChildren(self):
        self.children['menu'] = None

    def setChildView(self, resourceID, view):
        self.children[resourceID] = view


class ModsListApi(object):
    """g_modsListApi of ModsList API: its entries by id."""

    def __init__(self):
        self.entries = {}

    def addModification(self, id, **entry):
        self.entries[id] = entry

    def removeModification(self, id):
        del self.entries[id]


class DebugShape(object):
    """A shape of the debug drawer: its kind ('cylinder', 'cone', 'sphere') and what was set of
    it."""

    def __init__(self, kind):
        self.kind = kind
        self.set = {}
        sys.modules['DebugDrawer'].drawn.append(self)

    def _put(self, name, *values):
        self.set[name] = values[0] if len(values) == 1 else values
        return self

    def colour(self, value):
        return self._put('colour', value)

    def zTest(self, value):
        return self._put('zTest', value)

    def endPoints(self, start, end):
        return self._put('endPoints', start, end)

    def radius(self, value):
        return self._put('radius', value)

    def position(self, value):
        return self._put('position', value)

    def scale(self, value):
        return self._put('scale', value)

    def transform(self, value):
        return self._put('transform', value)


class DebugDrawer(object):
    """DebugDrawer.DebugDrawer(): its shapes go into the module's list drawn."""

    @staticmethod
    def cylinder():
        return DebugShape('cylinder')

    @staticmethod
    def cone():
        return DebugShape('cone')

    @staticmethod
    def sphere():
        return DebugShape('sphere')


def _decode_gun_angles(code, pitch_limits):
    # common/gun_rotation_shared.py.
    pi, (low, high) = 3.141592653589793, pitch_limits
    return pi * 2.0 * (code >> 6 & 1023) / 1024 - pi, low + (code & 63) / 63 * (high - low)


def _add_module(name):
    # The module, with the modules it is in.
    parent, _, child = name.rpartition('.')
    if parent and parent not in sys.modules:
        _add_module(parent)
    module = sys.modules[name] = types.ModuleType(name)
    if parent:
        setattr(sys.modules[parent], child, module)
    return module


def install():
    """Put the stubs into sys.modules."""
    for name in MODULES:
        _add_module(name)
    modules = sys.modules
    _install_ui(modules)
    modules['Avatar'].PlayerAvatar = PlayerAvatar
    modules['Vehicle'].Vehicle = Vehicle
    modules['OwnVehicleBase'].OwnVehicleBase = OwnVehicleBase
    modules['VehicleEffects'].DamageFromShotDecoder = DamageFromShotDecoder
    modules['DebugDrawer'].DebugDrawer = DebugDrawer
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
    modules['skeletons.gui.battle_session'].IBattleSessionProvider = type(
        'IBattleSessionProvider', (object,), {})
    modules['PlayerEvents'].g_playerEvents = types.ModuleType('g_playerEvents')
    messenger_events = types.ModuleType('g_messengerEvents')
    messenger_events.serviceChannel = types.ModuleType('serviceChannel')
    modules['messenger.proto.events'].g_messengerEvents = messenger_events
    Client()


def _install_ui(modules):
    modules['frameworks.wulf'].ViewModel = ViewModel
    modules['frameworks.wulf'].Array = ModelArray
    modules['frameworks.wulf'].WindowFlags = FixedDict(WINDOW=1)
    modules['frameworks.wulf'].WindowLayer = FixedDict(SUB_VIEW=3)
    modules['frameworks.wulf'].WindowStatus = FixedDict(LOADED=3, DESTROYED=5)
    modules['gui.impl.gen'].R = Resource()
    modules['gui.impl.pub'].WindowImpl = WindowImpl
    modules['gui.impl.pub.view_component'].ViewComponent = ViewComponent
    modules['gui.app_loader.settings'].APP_NAME_SPACE = FixedDict(
        SF_LOBBY='lobby', SF_BATTLE='battle')
    states = modules['gui.lobby_state_machine.states']
    states.LobbyStateDescription = LobbyStateDescription
    states.SubScopeSubLayerState = LobbyState
    states.SFViewLobbyState = type('ViewLobbyState', (LobbyState,), {'STATE_ID': ''})
    modules['gui.Scaleform.framework'].ViewSettings = ViewSettings
    modules['gui.Scaleform.framework'].ScopeTemplates = FixedDict(LOBBY_SUB_SCOPE='lobbySubScope')
    modules['gui.Scaleform.framework.entities.View'].ViewKey = namedtuple('ViewKey', 'alias')
    shared, events = modules['gui.shared'], modules['gui.shared.events']
    shared.EVENT_BUS_SCOPE = FixedDict(DEFAULT='default', GLOBAL='default', LOBBY='lobby')
    events.AppLifeCycleEvent = FixedDict(INITIALIZING='appLifeCycle/initializing')
    events.LobbySimpleEvent = type('LobbySimpleEvent', (SharedEvent,), {
        'NOTIFY_CURSOR_OVER_3DSCENE': 'notifyCursorOver3dScene'})
    modules['gui.hangar_cameras.hangar_camera_common'].CameraRelatedEvents = type(
        'CameraRelatedEvents', (SharedEvent,), {
            'LOBBY_VIEW_MOUSE_MOVE': 'cameraRelatedEvents/lobbyViewMouseMove',
            'FORCE_DISABLE_IDLE_PARALAX_MOVEMENT':
                'cameraRelatedEvents/forceDisableIdleParalaxMovement'})
    modules['cgf_components.hangar_camera_manager'].HangarCameraSystem = HangarCameraSystem
    modules['cgf_components.armor_inspector_component'].ArmorInspectorComponent = (
        ArmorInspectorComponent)
    modules[PENETRATION_UTILS].setShellParamsFromVehicle = _set_shell_params
    modules[ARMOR_TOOLTIP].ArmorTooltipWindow = ArmorTooltipWindow
    # Taken by name when a module of the mod is imported: they ask the client's mouse.
    modules[ARMOR_UTILS].getCollisionsAtCursor = (
        lambda entity: modules[ARMOR_UTILS].mouse.collisions(entity))
    modules[ARMOR_UTILS].getMaterialsAtCursor = _materials_at_cursor
    modules[ARMOR_UTILS].stackMaterials = lambda materials, tier: materials
    modules[PENETRATION_UTILS].calculatePenetrationInfo = (
        lambda shell_params, collisions: shell_params and FixedDict(chance=87))
    modules['helpers.collisions'].SegmentCollisionResultExt = namedtuple(
        'SegmentCollisionResultExt', 'dist hitAngleCos matInfo compName')
    modules['shared_utils.vehicle_utils'].getMatinfo = _mat_info
    modules['items.components.component_constants'] \
        .MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS = 3.0
    _install_hit_details(modules)
    modules[ARMOR_UTILS].getCursorPositionInPixels = lambda: modules[ARMOR_UTILS].mouse.pixels
    modules['gui'].g_mouseEventHandlers = set()
    messages = modules['gui.SystemMessages']
    messages.SM_TYPE = FixedDict(Information='information')
    messages.pushMessage = _push_message
    modules['gui.shared.notifications'].NotificationPriorityLevel = FixedDict(MEDIUM='medium')
    modules['gui.hangar_vehicle_appearance'].HangarVehicleAppearance = HangarVehicleAppearance
    modules['CurrentVehicle'].g_currentPreviewVehicle = PreviewVehicle()
    modules['CurrentVehicle'].g_currentVehicle = CurrentVehicle()
    events.ViewEventType = FixedDict(LOAD_VIEW='viewEvent/loadView')
    for interface in ('skeletons.gui.app_loader.IAppLoader', 'skeletons.gui.impl.IGuiLoader',
                      'skeletons.gui.shared.utils.IHangarSpace',
                      'skeletons.gui.shared.IItemsCache',
                      'skeletons.gui.game_control.IExternalLinksController',
                      'skeletons.gui.customization.ICustomizationService',
                      'skeletons.account_helpers.settings_core.ISettingsCore'):
        module, _, name = interface.rpartition('.')
        setattr(modules[module], name, type(name, (object,), {}))
    for module, name in FOOTERS:
        footer = type(name, (Footer,), {'_initChildren': lambda self: Footer._initChildren(self)})
        setattr(_add_module(module), name, footer)
    _add_module(GF_MOD_INJECT)
    _add_module(MODS_LIST_API)
    # Taken by name when a module of the mod is imported: one for all clients.
    shared.g_eventBus = EventBus()
    modules['helpers'].getClientLanguage = lambda: modules['helpers'].client_language


def _install_hit_details(modules):
    # The client's vehicles, shells and tooltips of the page's hit details.
    modules['gui.impl.lobby.common.view_wrappers'].createBackportTooltipDecorator = (
        _backport_tooltips)
    modules['gui.impl.backport'].createTooltipData = lambda **fields: fields
    modules['gui.Scaleform.genConsts.TOOLTIPS_CONSTANTS'].TOOLTIPS_CONSTANTS = FixedDict(
        CONTEXT_VEHICLE_MODULE='module', ARMOR_INSPECTOR_SHELL='shell')
    modules['gui.shared.gui_items.Vehicle'].Vehicle = lambda strCompactDescr: strCompactDescr
    modules['gui.battle_control.vehicle_getter'].getCrewMainRolesWithIndexes = _crew_with_indexes
    modules['gui.battle_control.vehicle_getter'].hasTurretRotator = (
        lambda descriptor: descriptor.has_turret)
    modules['gui'].TANKMEN_ROLES_ORDER_DICT = {'enum': (
        'commander', 'gunner1', 'gunner2', 'driver', 'radioman1', 'radioman2', 'loader1',
        'loader2')}
    # The cosine of the ricochet angle: 70 degrees, none of a high explosive shell.
    modules['gui.shared.utils.functions'].getShellImpactParams = (
        lambda shell_type: (0.0 if shell_type == 'HIGH_EXPLOSIVE' else 0.342, 0.0, 0.0, 0))
    # The penetration goes down along a straight line from 100 to 500 meters.
    modules['helpers_common'].computePiercingPowerAtDist = (
        lambda piercing, distance: piercing[0] + (piercing[1] - piercing[0])
        * max(0.0, distance - 100.0) / 400.0)
    modules['helpers'].int2roman = lambda number: ('', 'I', 'II', 'III', 'IV', 'V', 'VI')[number]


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
        self.camera = Camera()
        big_world.camera = lambda: self.camera
        # The engine's callbacks waiting: {id: (seconds, function)}.
        self.callbacks = {}
        # The height of the hangar's ground, None without it; it tells the space and the flags.
        self.ground_height = 0.0
        self.ground_searches = []
        big_world.wg_collideSegment = self._collide_segment
        # The debug drawer's shapes drawn (DebugShape), in order.
        self.drawn = sys.modules['DebugDrawer'].drawn = []
        big_world.callback = self._add_callback
        big_world.cancelCallback = lambda callback_id: self.callbacks.pop(callback_id)
        sys.modules['BattleReplay'].isPlaying = lambda: self.is_replay
        # The controllers of the battle's mode; battleField is None in a mode without it.
        self.controllers = FixedDict(battleField=BattleFieldCtrl(self.arena))
        session = FixedDict(getArenaDP=lambda: ArenaDataProvider(self.platoons),
                            dynamic=self.controllers)
        self._set_up_lobby(session)
        self.player_events = sys.modules['PlayerEvents'].g_playerEvents
        for name in ('onAvatarReady', 'onRoundFinished', 'onAvatarBecomeNonPlayer',
                     'onAccountShowGUI'):
            setattr(self.player_events, name, Event())
        messenger_events = sys.modules['messenger.proto.events'].g_messengerEvents
        self.service_channel = messenger_events.serviceChannel
        self.service_channel.onChatMessageReceived = Event()

    def _collide_segment(self, space_id, start, end, skip_flags):
        self.ground_searches.append((space_id, skip_flags))
        if self.ground_height is None or not end.y <= self.ground_height <= start.y:
            return None
        return FixedDict(closestPoint=Vector3(start.x, self.ground_height, start.z))

    def _add_callback(self, seconds, function):
        callback_id = max(self.callbacks or [0]) + 1
        self.callbacks[callback_id] = (seconds, function)
        return callback_id

    def run_callbacks(self):
        """The time of the callbacks waiting has come: the engine calls them."""
        callbacks, self.callbacks = self.callbacks, {}
        for callback_id in sorted(callbacks):
            callbacks[callback_id][1]()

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

    def _set_up_lobby(self, session):
        modules = sys.modules
        # The game's resources: the pictures of a map, the files of the optional mods installed.
        self.resources = {'gui/maps/icons/map/99_poland.png'}
        modules['ResMgr'].isFile = lambda path: path in self.resources
        modules['ResMgr'].openSection = {
            'gui/flash/atlases/battleAtlas.xml': FixedDict(values=atlas_items)}.__getitem__
        modules['ResMgr'].purge = lambda path, is_recursive: None
        self.language = 'en'
        self.event_bus = modules['gui.shared'].g_eventBus
        self.event_bus.listeners.clear()
        del self.event_bus.handled[:]
        modules['gui.shared'].events = modules['gui.shared.events']
        modules['gui.lobby_state_machine.states'].went_to = []
        modules['gui.lobby_state_machine.states'].went_back = []
        self.lobby_app = LobbyApp()
        self.entities_factory = EntitiesFactory()
        self._set_up_hangar(modules)
        # The links opened in the system browser.
        self.opened_links = []
        services = {
            modules['skeletons.gui.battle_session'].IBattleSessionProvider: session,
            modules['skeletons.gui.app_loader'].IAppLoader: FixedDict(
                getApp=lambda: self.lobby_app),
            modules['skeletons.gui.impl'].IGuiLoader: FixedDict(
                entitiesFactory=self.entities_factory),
            modules['skeletons.gui.shared.utils'].IHangarSpace: self.hangar_space,
            modules['skeletons.account_helpers.settings_core'].ISettingsCore: FixedDict(
                interfaceScale=FixedDict(get=lambda: self.interface_scale)),
            modules['skeletons.gui.shared'].IItemsCache: FixedDict(items=FixedDict(
                getItemByCD=lambda type_cd: FixedDict(descriptor=FixedDict(
                    makeCompactDescr=lambda: 'default %d' % type_cd)))),
            modules['skeletons.gui.customization'].ICustomizationService: FixedDict(
                getEmptyOutfitWithNationalEmblems=lambda vehicleCD: ('emblems', vehicleCD)),
            modules['skeletons.gui.game_control'].IExternalLinksController: FixedDict(
                open=self.opened_links.append),
        }
        modules['helpers'].dependency.instance = lambda interface: services[interface]
        self.injected = []
        modules[GF_MOD_INJECT].gf_mod_inject = (
            lambda model, name, styles, modules: self.injected.append((name, styles, modules)))
        self.mods_list = modules[MODS_LIST_API].g_modsListApi = ModsListApi()
        self._set_up_names(modules)

    def _set_up_hangar(self, modules):
        # The hangar space, the marks on the guns, its camera system and the preview vehicle.
        self.hangar_space = HangarSpace()
        HangarVehicleAppearance._getThisVehicleDossierInsigniaRank = _player_marks
        self.camera_system = HangarCameraSystem()
        modules['CGF'].getSystem = lambda space_id, cls: (
            self.camera_system if space_id == self.hangar_space.spaceID else None)
        self.preview_vehicle = modules['CurrentVehicle'].g_currentPreviewVehicle
        self.preview_vehicle.item = None
        # The shots the armor overlay's penetration chance was set for.
        self.shell_params = modules[PENETRATION_UTILS].shell_params = []
        # The mouse, the interface's scale, the armor tooltip's windows made, in order.
        self.mouse = modules[ARMOR_UTILS].mouse = Mouse()
        self.interface_scale = 1
        self.mouse_handlers = modules['gui'].g_mouseEventHandlers
        self.mouse_handlers.clear()
        modules['GUI'].mcursor = lambda: self.mouse
        modules['GUI'].switchArmorInspectorCursor = self.mouse.set_armor_cursor
        modules['BigWorld'].target = lambda: self.mouse.target
        self.armor_tooltips = modules[ARMOR_TOOLTIP].windows = []
        # The client's messages, (text, type, priority).
        self.messages = modules['gui.SystemMessages'].messages = []
        for vehicle in (self.preview_vehicle, modules['CurrentVehicle'].g_currentVehicle):
            vehicle.hangar_space = self.hangar_space

    @staticmethod
    def _set_up_names(modules):
        # The client's caches: the maps, the vehicles, the texts; the dates in UTC.
        modules['ArenaType'].g_cache = {
            1245: FixedDict(name='Murovanka', geometryName='99_poland', gameplayName='ctf',
                            boundingBox=(FixedDict(x=-500.0, y=-400.0),
                                         FixedDict(x=500.0, y=600.0)))}
        types = [FixedDict(name=name, shortUserString=short, compactDescr=type_cd,
                           vehicle_class=vehicle_class, level=6, isWheeledVehicle=False,
                           crewRoles=(('commander',), ('driver',), ('gunner', 'radioman'),
                                      ('loader',), ('loader',)))
                 for type_cd, name, short, vehicle_class in VEHICLE_TYPES]
        by_type_cd = {vehicle_type.compactDescr: vehicle_type for vehicle_type in types}
        by_name = {vehicle_type.name: vehicle_type for vehicle_type in types}
        vehicles = modules['items.vehicles']
        vehicles.getVehicleType = lambda type_cd: by_type_cd[type_cd]
        vehicles.getVehicleClass = lambda type_cd: by_type_cd[type_cd].vehicle_class
        vehicles.g_list = FixedDict(
            getIDsByName=lambda name: (name,),
            getList=lambda nation: {type_cd >> 8 for type_cd in by_type_cd
                                    if type_cd >> 4 & 15 == nation} or None)
        vehicles.g_cache = FixedDict(vehicle=lambda name: by_name[name])
        Client._set_up_shells(modules)
        # The client gives a key it has no text of back.
        modules['helpers.i18n'].makeString = lambda key: CLIENT_TEXTS.get(key, key)
        backport = modules['gui.impl.backport']
        backport.getShortDateFormat = lambda moment: time.strftime('%d.%m.%Y', time.gmtime(moment))
        backport.getShortTimeFormat = lambda moment: time.strftime('%H:%M', time.gmtime(moment))

    @staticmethod
    def _set_up_shells(modules):
        # items: the item types of the compact descriptors, the shells, the vehicles' guns.
        items, vehicles = modules['items'], modules['items.vehicles']
        items.ITEM_TYPES = FixedDict(shell=10, equipment=11)
        items.parseIntCompactDescr = lambda cd: (cd & 15, cd >> 4 & 15, cd >> 8 & 65535)
        items.vehicles = vehicles

        def shell(compact_descr):
            kind, is_gold, caliber = SHELLS[compact_descr]
            return FixedDict(kind=SHELL_TYPES_LIST[kind], kindIdx=kind, isGold=is_gold,
                             caliber=caliber, compactDescr=compact_descr,
                             type=SHELL_TYPES_LIST[kind], armorDamage=(240.0, 240.0),
                             iconName='icon_%d' % compact_descr)

        def vehicle_descr(compactDescr):
            # The vehicle with its modules; the SPG has no turret.
            shots = [FixedDict(shell=shell(cd), piercingPower=(200.0, 160.0))
                     for cd in GUN_SHELLS[compactDescr.encode('hex')]]
            vehicle_type = vehicles.getVehicleType(vehicle_type_cd(compactDescr))
            has_turret = vehicle_type.vehicle_class != 'SPG'
            turret = FixedDict(level=5, compactDescr=501)
            return FixedDict(
                type=vehicle_type, gun=FixedDict(shots=shots, level=6, compactDescr=601),
                turret=turret, turrets=[turret], has_turret=has_turret,
                hull=FixedDict(fakeTurrets={'lobby': () if has_turret else (0,)}),
                isTrackWithinTrack=False, chassis=FixedDict(),
                extras={index: FixedDict(name=name) for index, name in EXTRAS.items()})

        vehicles.getItemByCompactDescr = shell
        vehicles.isItemWithCompactDescrExist = SHELLS.__contains__
        vehicles.VehicleDescr = vehicle_descr

        def vehicle_type_cd(compact_descr):
            # items.vehicles.getVehicleTypeCompactDescr.
            header, low, high = (ord(byte) for byte in compact_descr[:3])
            return 1 + ((header >> 4 & 15) << 4) + ((low + (high << 8 if header & 2 else 0)) << 8)

        vehicles.getVehicleTypeCompactDescr = vehicle_type_cd

    @property
    def language(self):
        """The client's language."""
        return sys.modules['helpers'].client_language

    @language.setter
    def language(self, value):
        sys.modules['helpers'].client_language = value

    def install_mod(self, module):
        """Put the optional mod into the game's resources, compiled."""
        self.resources.add('scripts/client/%s.pyc' % module.replace('.', '/'))

    @property
    def went_to(self):
        """The ids of the lobby states the mod went to."""
        return sys.modules['gui.lobby_state_machine.states'].went_to

    @staticmethod
    def footer(name):
        """A new footer of the class with the name, after it made its children."""
        module = [module for module, footer in FOOTERS if footer == name][0]
        footer = getattr(sys.modules[module], name)()
        footer._initChildren()
        return footer

    def initialize_lobby(self):
        """A new lobby app initializes (after each login): its state machine is configured."""
        self.lobby_app = LobbyApp()
        self.event_bus.handleEvent(FixedDict(eventType='appLifeCycle/initializing', ns='lobby'))
        self.lobby_app.stateMachine.configure()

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
        self.enemy.onHealthChanged(1210, 1450, self.RECORDER, 0, 0)
        self.enemy.onHealthChanged(-13, 1210, self.RECORDER, 0, 0)
        self.server_time = 315.08
        self.explode(self.recorder, self.ENEMY)
        self.platoons[self.ALLY] = 2
        arena.onVehicleUpdated(self.ALLY)
        self.server_time = 545.5
        arena.onPeriodChange(ArenaPeriod.AFTERBATTLE, 575.3, 30.0, None)
        events.onRoundFinished(1, 1)
        events.onAvatarBecomeNonPlayer()
        self.send_results(1)
