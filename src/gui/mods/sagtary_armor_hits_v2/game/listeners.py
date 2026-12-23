"""GameListeners: the mod's subscriptions and hooks in the client.

A callback goes one way: the raw call to the trace, the mapper, the event bus. Calls about a battle
count only from onAvatarReady to onAvatarBecomeNonPlayer: while a battle loads, the client gets
calls too, and it gets the state of the player's vehicle again right after onAvatarReady.
"""
from __future__ import absolute_import, division, print_function

import logging
from functools import partial

import BigWorld
from Avatar import PlayerAvatar
from avatar_components.vehicle_health_broadcast_listener_component import \
    VehicleHealthBroadcastListenerComponent
from chat_shared import SYS_MESSAGE_TYPE
from gui.battle_control.controllers.battle_field_ctrl import BattleFieldCtrl
from messenger.proto.events import g_messengerEvents
from OwnVehicleBase import OwnVehicleBase
from PlayerEvents import g_playerEvents
from Vehicle import Vehicle

from . import mapper
from .error_boundary import error_boundary
from .serialize import to_json, to_time

# (class, method, mapper function); without a function the call is only for the trace.
_HOOKS = (
    (Vehicle, 'showDamageFromShot', mapper.shot_damage_shown),
    (Vehicle, 'showDamageFromExplosion', mapper.explosion_damage_shown),
    (OwnVehicleBase, 'onBattleEvents', mapper.battle_events_received),
    (OwnVehicleBase, 'showOwnVehicleHitDirection', mapper.hit_direction_shown),
    (OwnVehicleBase, 'update_vehicleAmmoList', mapper.ammo_changed),
    (OwnVehicleBase, 'update_vehicleDamageInfoList', mapper.damage_info_changed),
    (PlayerAvatar, 'showShotResults', mapper.shot_results_shown),
    (PlayerAvatar, 'showOtherVehicleDamagedDevices', mapper.other_vehicle_damaged_devices_shown),
    # A slot of the ammo got another item: this goes past update_vehicleAmmoList.
    (PlayerAvatar, 'resetVehicleAmmo', None),
    # The health the client keeps of each vehicle, also of one it has no entity of: the server's
    # own call about it, then all that changes what BattleFieldCtrl.getVehicleHealthInfo returns.
    (VehicleHealthBroadcastListenerComponent, 'onVehicleHealthChanged', None),
    (BattleFieldCtrl, 'setVehicleHealth', None),
    (BattleFieldCtrl, 'setVehicleVisible', None),
    (BattleFieldCtrl, 'invalidateArenaInfo', None),
)


class GameListeners(object):
    """Listens to the client and gives the bus the mod's events."""

    def __init__(self, hooks, bus, trace, before_battle):
        """Take the GameHooks, the EventBus, the logger of raw calls and before_battle(arena_unique_id).

        before_battle is called when the player enters a battle, before anything of it is handled.
        """
        self._hooks = hooks
        self._bus = bus
        self._trace = trace
        self._before_battle = before_battle
        # The battle the player is in, from onAvatarReady to onAvatarBecomeNonPlayer.
        self._arena_unique_id = None
        # (event, callback) subscribed for the session and for the battle.
        self._subscriptions = []
        self._arena_subscriptions = []

    def start(self):
        """Hook and subscribe; AttributeError when the client has no such method or event."""
        for cls, name, to_event in _HOOKS:
            full_name = '%s.%s' % (cls.__name__, name)
            self._hooks.listen(cls, name, partial(self._on_method, full_name, to_event))
        for event, name, callback in (
                (g_playerEvents.onAvatarReady, 'onAvatarReady', self._on_avatar_ready),
                (g_playerEvents.onRoundFinished, 'onRoundFinished',
                 partial(self._on_event, 'onRoundFinished', mapper.round_finished)),
                (g_playerEvents.onAvatarBecomeNonPlayer, 'onAvatarBecomeNonPlayer',
                 self._on_avatar_left),
                (g_playerEvents.onAccountShowGUI, 'onAccountShowGUI', self._on_account_show_gui),
                (g_messengerEvents.serviceChannel.onChatMessageReceived, 'onChatMessageReceived',
                 self._on_chat_message)):
            self._subscribe(self._subscriptions, event, name, callback)

    def stop(self):
        """Unsubscribe and unhook what was started."""
        self._unsubscribe(self._arena_subscriptions)
        self._unsubscribe(self._subscriptions)
        self._hooks.stop()

    def _subscribe(self, subscriptions, event, name, callback):
        guarded = error_boundary(name, callback)
        event += guarded
        subscriptions.append((event, guarded))

    def _unsubscribe(self, subscriptions):
        while subscriptions:
            event, guarded = subscriptions.pop()
            event -= guarded

    def _enter_battle(self, player):
        self._arena_unique_id = player.arenaUniqueID
        arena = player.arena
        for event, name, to_event in (
                (arena.onPeriodChange, 'onPeriodChange', mapper.arena_period_changed),
                (arena.onNewVehicleListReceived, 'onNewVehicleListReceived',
                 mapper.player_list_received),
                (arena.onVehicleAdded, 'onVehicleAdded', mapper.player_added),
                (arena.onVehicleUpdated, 'onVehicleUpdated', mapper.player_updated)):
            self._subscribe(self._arena_subscriptions, event, name,
                            partial(self._on_event, name, to_event))

    def _leave_battle(self):
        self._arena_unique_id = None
        self._unsubscribe(self._arena_subscriptions)

    def _server_time(self):
        # Out of a battle the client's clock of the server tells nothing of one. At the start of a
        # replay it is not set and reads like 4.59e-72: to_time makes it 0.0.
        return None if self._arena_unique_id is None else to_time(BigWorld.serverTime())

    def _trace_call(self, name, server_time, args, entity_id=None):
        if self._trace.isEnabledFor(logging.DEBUG):
            data = {'entity_id': entity_id, 'args': to_json(args)}
            self._trace.debug(name, extra={'server_time': server_time, 'data': data})

    def _trace_health_infos(self, server_time):
        # What the client's API returns of each vehicle, next to the health of its entity.
        if self._trace.isEnabledFor(logging.DEBUG):
            self._trace.debug('BattleFieldCtrl.getVehicleHealthInfo', extra={
                'server_time': server_time, 'data': mapper.health_infos()})

    def _on_method(self, name, to_event, entity, *args, **kwargs):
        # A hooked method of an entity, of its OwnVehicle component or of a controller (no id).
        server_time = self._server_time()
        owner = entity.entity if isinstance(entity, OwnVehicleBase) else entity
        self._trace_call(name, server_time, args, getattr(owner, 'id', None))
        if to_event is not None and self._arena_unique_id is not None:
            event = to_event(self._arena_unique_id, server_time, entity, *args, **kwargs)
            # None: a hit the battle does not keep (mapper._is_kept).
            if event is not None:
                self._bus.handle(event)
                if isinstance(entity, Vehicle):
                    self._trace_health_infos(server_time)

    def _on_event(self, name, to_event, *args):
        # An event of the client about the battle the player is in.
        server_time = self._server_time()
        self._trace_call(name, server_time, args)
        if self._arena_unique_id is not None:
            self._bus.handle(to_event(self._arena_unique_id, server_time, *args))

    def _on_avatar_ready(self):
        self._leave_battle()
        self._enter_battle(BigWorld.player())
        self._before_battle(self._arena_unique_id)
        server_time = self._server_time()
        self._trace_call('onAvatarReady', server_time, ())
        self._bus.handle(mapper.avatar_ready(self._arena_unique_id, server_time))
        self._trace_health_infos(server_time)

    def _on_avatar_left(self):
        arena_unique_id = self._arena_unique_id
        self._leave_battle()
        self._trace_call('onAvatarBecomeNonPlayer', None, ())
        # None: the player left while the battle was loading.
        if arena_unique_id is not None:
            self._bus.handle(mapper.avatar_left(arena_unique_id))

    def _on_account_show_gui(self, *args):
        self._trace_call('onAccountShowGUI', None, ())

    def _on_chat_message(self, client_id, message):
        if message is None or message.type != SYS_MESSAGE_TYPE.battleResults.index():
            return
        if not message.data:
            return
        # Of the results only these two: the rest is the player's account.
        args = (message.data.get('arenaUniqueID'), message.data.get('isWinner'))
        self._trace_call('battleResults', None, args)
        self._bus.handle(mapper.battle_results_received(message.data))
