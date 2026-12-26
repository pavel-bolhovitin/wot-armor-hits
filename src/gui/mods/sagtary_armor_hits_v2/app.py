"""App: makes the objects of the mod and wires them, the one place that knows them all."""
from __future__ import absolute_import, division, print_function

import logging
from functools import partial

from . import config
from .game import mapper
from .game.battle_modes import group_of
from .game.error_boundary import error_boundary
from .game.hooks import GameHooks
from .game.listeners import GameListeners
from .models import events
from .services import handlers
from .services.event_bus import EventBus
from .services.saved_battles import BattleFiles, load_saved_battles
from .storage.json_archive import JsonBattleArchive
from .storage.json_settings import JsonSettings
from .storage.memory_repository import InMemoryBattleRepository
from .storage.trace import BattleTraceHandler
from .ui.hits_page.hits_page import HitsPage
from .ui.lobby_button import LobbyButton
from .ui.vehicle_items import ClientVehicleItems

_PACKAGE = __name__.rpartition('.')[0]
_TRACE = _PACKAGE + '.trace'
_TRACE_OFF = logging.CRITICAL + 1


def make_handlers(repository, archive, settings, group_of, decisions):
    """Return {event class: handler(event)} with what the handlers need bound to them."""
    in_battle = {
        events.ArenaPeriodChanged: handlers.handle_arena_period_changed,
        events.PlayersChanged: handlers.handle_players_changed,
        events.ShotDamageShown: handlers.handle_shot_damage_shown,
        events.ExplosionDamageShown: handlers.handle_explosion_damage_shown,
        events.BattleEventsReceived: handlers.handle_battle_events_received,
        events.HitDirectionShown: handlers.handle_hit_direction_shown,
        events.AmmoChanged: handlers.handle_ammo_changed,
        events.DamageInfoChanged: handlers.handle_damage_info_changed,
        events.ShotResultsShown: handlers.handle_shot_results_shown,
        events.OtherVehicleDamagedDevicesShown:
            handlers.handle_other_vehicle_damaged_devices_shown,
        events.VehicleDestroyed: handlers.handle_vehicle_destroyed,
        events.RoundFinished: handlers.handle_round_finished,
    }
    bound = {event: partial(handler, repository=repository)
             for event, handler in in_battle.items()}
    bound[events.AvatarReady] = partial(
        handlers.handle_avatar_ready, repository=repository, decisions=decisions)
    for event, handler in (
            (events.AvatarLeft, handlers.handle_avatar_left),
            (events.BattleResultsReceived, handlers.handle_battle_results_received)):
        bound[event] = partial(handler, repository=repository, archive=archive, settings=settings,
                               group_of=group_of, decisions=decisions)
    return bound


class App(object):
    """The mod from the start of the client to its end. Making it changes nothing in the client."""

    def __init__(self, app_version):
        self._app_version = app_version
        self._settings = JsonSettings(config.SETTINGS_PATH, config.DEFAULT_SETTINGS)
        # A broken file does not stop the mod: the settings stay as they are.
        self._load_settings = error_boundary('read the settings', self._settings.load)
        self._trace = logging.getLogger(_TRACE)
        self._trace.setLevel(_TRACE_OFF)
        self._trace_handler = BattleTraceHandler(config.TRACE_DIR, config.TRACE_BATTLES_KEPT)
        self._decisions = logging.getLogger(_TRACE + '.decision')
        repository = self._repository = InMemoryBattleRepository(config.BATTLES_IN_MEMORY)
        archive = self._archive = JsonBattleArchive(
            config.BATTLES_DIR, app_version, error_boundary)
        bus = EventBus(
            make_handlers(repository, archive, self._settings, group_of, self._decisions),
            logging.getLogger(_TRACE + '.event'))
        self._listeners = GameListeners(GameHooks(), bus, logging.getLogger(_TRACE + '.game'),
                                        self._before_battle)
        self._page = HitsPage(repository, self._settings, ClientVehicleItems(),
                              BattleFiles(repository, archive, config.MORE_BATTLES))
        self._lobby_button = LobbyButton(GameHooks(),
                                         error_boundary('open the page', self._page.open))

    def start(self):
        """Read the settings, set up the logs, read the saved battles, listen to the client, add
        the page and its button."""
        self._load_settings()
        self._set_up_logs()
        self._start_trace('start')
        load_saved_battles(self._repository, self._archive, config.BATTLES_IN_MEMORY,
                           self._decisions)
        self._listeners.start()
        self._page.start()
        lobby_button = self._lobby_button.start(self._settings.show_button_in_mods_menu)
        self._log_decision('app_started', lobby_button=lobby_button)

    def stop(self):
        """Stop what was started, also after a start that failed."""
        self._lobby_button.stop()
        self._page.stop()
        self._listeners.stop()
        self._log_decision('app_stopped')
        self._trace.setLevel(_TRACE_OFF)
        self._trace.removeHandler(self._trace_handler)
        self._trace_handler.close()

    def _set_up_logs(self):
        # Only the loggers of this package: logging is one for the client and all mods.
        logging.getLogger(_PACKAGE).setLevel(logging.ERROR)
        self._trace.propagate = False
        self._trace.addHandler(self._trace_handler)

    def _start_trace(self, kind, arena_unique_id=None):
        # A new trace file with the debug setting; without it nothing is written.
        self._trace.setLevel(_TRACE_OFF)
        self._trace_handler.close_file()
        if self._settings.debug:
            self._trace_handler.open_file(kind, arena_unique_id)
            self._trace.setLevel(logging.DEBUG)
            self._log_decision(
                'trace_started', app_version=self._app_version,
                client_version=mapper.client_version(), settings=self._settings.to_dict())

    def _before_battle(self, arena_unique_id):
        # The settings file can change between battles, never in one.
        self._load_settings()
        self._start_trace('battle', arena_unique_id)

    def _log_decision(self, name, **data):
        self._decisions.debug(name, extra={'server_time': None, 'data': data})
