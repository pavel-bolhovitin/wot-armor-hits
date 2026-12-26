"""HitsPage: the mod's page over the 3D hangar, built like the client's vehicle armor page.

- The window: the Scaleform view setting PAGE_ALIAS, a Gameface window (WindowImpl) in the sub view
  layer. Its content is HitsPageView, the layout R.mods.sagtary_armor_hits_v2.views.HitsPage
  (res/gui/gen_resources/sagtary_armor_hits_v2.json). The view gives each component of the page
  its part of the view model (HitsPageModel) and its data, through the component's presenter, and
  the commands of the page to the presenters.
- The state: HitsPageState, a page of the lobby navigation (child of SubScopeSubLayerState).
  Entering it fires LOAD_VIEW for PAGE_ALIAS, and HitsPage loads the window (App.loadView), as the
  client's package business handlers do.
- The state has no LobbyStateFlags.HANGAR flag, so the lobby shows the page header: the hangar
  button, which closes the page, the page's title, the wallet. Escape on the page without an open
  menu closes it too: the state goes back to the one it was entered from (goBack).
- The page supports the full screen mode (HitsPage.js): the lobby draws its header and footer over
  it, not as opaque bars around it. The page is transparent, so the hangar shows through it.
- The 3D hangar (ui/hangar/scene.py) is the page's while the state is entered: the state opens
  and closes it, the view shows the chosen hit and the chosen armor overlay in it and passes it
  the mouse.

The window's setting, the state and its transition are put into the lobby app each time it
initializes.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import WindowFlags, WindowLayer
from gui.app_loader.settings import APP_NAME_SPACE
from gui.impl.gen import R
from gui.impl.lobby.common.view_wrappers import createBackportTooltipDecorator
from gui.impl.pub import WindowImpl
from gui.impl.pub.view_component import ViewComponent
from gui.lobby_state_machine.states import (LobbyStateDescription, SFViewLobbyState,
                                            SubScopeSubLayerState)
from gui.Scaleform.framework import ScopeTemplates, ViewSettings
from gui.Scaleform.framework.entities.View import ViewKey
from gui.shared import EVENT_BUS_SCOPE, events, g_eventBus
from gui.shared.events import ViewEventType
from helpers import dependency
from skeletons.gui.app_loader import IAppLoader
from skeletons.gui.impl import IGuiLoader

from ...game.error_boundary import error_boundary
from ...queries.battle_list import battle_list
from ...queries.known_vehicles import with_known_vehicles
from ..battle_atlas import BattleAtlas
from ..hangar.scene import HangarScene
from ..texts import NAME
from .battle_selector import BattleSelectorPresenter
from .camera_buttons import CameraButtonsPresenter
from .hit_details import HitDetailsPresenter
from .hits_page_model import HitsPageModel
from .hits_panel import HitsPanelPresenter, HitsPanelSession
from .minimap import MinimapPresenter
from .overlay_select import OverlaySelectPresenter
from .scene import ScenePresenter
from .settings_menu import SettingsMenuPresenter

# The alias of the page's Scaleform view setting.
PAGE_ALIAS = 'sagtaryArmorHitsV2Page'


class HitsPageView(ViewComponent):
    """The page: the battle selector, the hits of the selected battle, the settings menu, the
    overlay select, the camera buttons; the chosen hit and overlay in the 3D scene, the chosen
    hit on the minimap and in the hit details."""

    def __init__(self, repository, settings, items, session, scene, files, atlas):
        super(HitsPageView, self).__init__(R.mods.sagtary_armor_hits_v2.views.HitsPage(),
                                           HitsPageModel)
        self._repository = repository
        self._files = files
        self._items = items
        # The selected battle as the page shows it, None without one.
        self._battle = None
        model = self.getViewModel()
        scene_presenter = self._scene_presenter = ScenePresenter(scene)
        self._scene = scene
        self._minimap = MinimapPresenter(model.minimap, atlas)
        self._hit_details = HitDetailsPresenter(model.hit_details, scene)
        self._tooltip_data = error_boundary('HitsPage: a module tooltip', self._module_tooltip)
        hits_panel = self._hits_panel = HitsPanelPresenter(model.hits_panel, session, settings,
                                                           items, self._show_hit)
        selector = self._battle_selector = BattleSelectorPresenter(model.battle_selector,
                                                                   self._show_battle)
        menu = self._settings_menu = SettingsMenuPresenter(
            model.settings_menu, settings, files, hits_panel.show_settings, self._show_battles)
        overlay = self._overlay_select = OverlaySelectPresenter(
            model.overlay_select, settings, scene_presenter.show_overlay)
        camera = self._camera_buttons = CameraButtonsPresenter(model.camera_buttons, scene)
        commands = (
            (model.battle_selector.onSelect, 'select a battle', selector.select),
            (model.battle_selector.onShowMore, 'show more battles', self._show_more_battles),
            (model.hits_panel.onSideFilter, 'filter the sides', hits_panel.filter_side),
            (model.hits_panel.onResultFilter, 'filter the results', hits_panel.filter_result),
            (model.hits_panel.onHit, 'choose a hit', hits_panel.choose),
            (model.hits_panel.onStep, 'step through the hits', hits_panel.step),
            (model.settings_menu.onToggle, 'turn a setting over', menu.toggle),
            (model.settings_menu.onSaving, 'keep the battles of a group', menu.set_saving),
            (model.settings_menu.onSave, 'save the battle', menu.save_battle),
            (model.settings_menu.onDelete, 'delete the battles', menu.delete_battles),
            (model.settings_menu.onOpenModPage, 'open the mod page', menu.open_mod_page),
            (model.overlay_select.onSelect, 'choose an overlay', overlay.select),
            (model.camera_buttons.onShooterView, 'turn the shooter view over',
             camera.toggle_shooter_view),
            (model.camera_buttons.onResetCamera, 'reset the camera', camera.reset_camera),
            (model.onClose, 'close the page', _close),
            (model.scene.onMoveSpace, 'move the camera', scene_presenter.move),
            (model.scene.onMouseOver3dScene, 'the mouse over the scene', scene_presenter.hover))
        # (command, handler): the client subscribes them while the view lives (_getEvents).
        self._events = tuple((command, error_boundary('HitsPage: ' + name, handler))
                             for command, name, handler in commands)

    @createBackportTooltipDecorator()
    def createToolTip(self, event):
        """The client asks for a tooltip of the page: one of its own windows for the module
        tooltips (getTooltipData), the page's simple ones as they are."""
        return super(HitsPageView, self).createToolTip(event)

    def getTooltipData(self, event):
        """The client's name of the tooltip of a module of the hit details."""
        return self._tooltip_data(event)

    def _module_tooltip(self, event):
        return self._hit_details.tooltip(int(event.getArgument('vehicle')),
                                         int(event.getArgument('module')))

    def _getEvents(self):
        return self._events

    def _onLoading(self, *args, **kwargs):
        super(HitsPageView, self)._onLoading(*args, **kwargs)
        error_boundary('HitsPage: show the battles', self._show)()

    def _show(self):
        # The overlay after the hit: the hangar puts it on the hit's vehicle with the hit's shot.
        self._scene.follow_hit_armor(self._hit_details.update)
        self._settings_menu.show()
        self._show_battles()
        self._overlay_select.show()
        self._camera_buttons.show()

    def _show_battles(self):
        self._battle_selector.show(battle_list(self._repository.all()), self._files.count_more())

    def _show_more_battles(self, args=None):
        # The command onShowMore(): the selected battle and its hit stay.
        self._files.load_more()
        self._battle_selector.update(battle_list(self._repository.all()),
                                     self._files.count_more())

    def _show_battle(self, arena_unique_id):
        self._battle = (None if arena_unique_id is None else with_known_vehicles(
            self._repository.get(arena_unique_id), self._items))
        self._hits_panel.show(self._battle)
        self._settings_menu.set_battle(arena_unique_id)

    def _show_hit(self, row):
        # The panel's chosen hit (queries.hit_rows.HitRow), None without one.
        self._scene_presenter.show_hit(row)
        self._minimap.show(self._battle, row)
        self._hit_details.show(row)


class HitsPageWindow(WindowImpl):
    """The page's window; the client makes it with the arguments of App.loadView. Its view
    factory has an argument settings of its own (the view's setting): the mod's settings come as
    mod_settings."""

    def __init__(self, layer, repository, mod_settings, items, session, scene, files, atlas,
                 **kwargs):
        super(HitsPageWindow, self).__init__(
            content=HitsPageView(repository, mod_settings, items, session, scene, files,
                                 atlas),
            wndFlags=WindowFlags.WINDOW, layer=layer)


@SubScopeSubLayerState.parentOf
class HitsPageState(SFViewLobbyState):
    """The page in the lobby navigation; the 3D hangar is the page's while it is entered."""

    STATE_ID = 'sagtaryArmorHitsV2'
    VIEW_KEY = ViewKey(PAGE_ALIAS)

    def __init__(self, scene):
        super(HitsPageState, self).__init__()
        self._scene = scene

    def getNavigationDescription(self):
        return LobbyStateDescription(title=NAME)

    def _onEntered(self, event):
        # Open before the view loads: the view shows the chosen hit in the scene.
        error_boundary('HitsPage: open the scene', self._scene.open)()
        super(HitsPageState, self)._onEntered(event)

    def _onExited(self):
        self._scene.close()
        super(HitsPageState, self)._onExited()


def _close():
    # The page's state goes back.
    machine = dependency.instance(IAppLoader).getApp().stateMachine
    machine.getStateByCls(HitsPageState).goBack()


def _add_transition(machine):
    machine.addNavigationTransitionFromParent(machine.getStateByCls(HitsPageState))


class HitsPage(object):
    """Puts the page into the client and opens it; the page shows the repository's battles.

    settings: the settings the page shows and changes (storage.json_settings.JsonSettings). items:
    services.interfaces.VehicleItems. files: services.saved_battles.BattleFiles, the battle
    list's and the settings menu's actions on the battle files. What the page keeps while the
    client runs (its filter, the 3D hangar's state, the battle atlas) is made here, once.
    """

    def __init__(self, repository, settings, items, files):
        self._repository = repository
        self._settings = settings
        self._items = items
        self._files = files
        self._session = HitsPanelSession()
        self._scene = HangarScene()
        self._atlas = BattleAtlas()
        # (event, listener, scope)
        self._listeners = (
            (events.AppLifeCycleEvent.INITIALIZING,
             error_boundary('HitsPage: the lobby app initializing', self._on_app_initializing),
             EVENT_BUS_SCOPE.DEFAULT),
            (ViewEventType.LOAD_VIEW,
             error_boundary('HitsPage: load the window', self._on_load_view),
             EVENT_BUS_SCOPE.LOBBY),
        )

    def start(self):
        """Listen to the lobby app."""
        for event, listener, scope in self._listeners:
            g_eventBus.addListener(event, listener, scope)

    def stop(self):
        """Stop listening: a lobby app initialized already keeps the page."""
        for event, listener, scope in self._listeners:
            g_eventBus.removeListener(event, listener, scope)

    @staticmethod
    def open():
        """Go to the page."""
        HitsPageState.goTo()

    def _on_app_initializing(self, event):
        if event.ns != APP_NAME_SPACE.SF_LOBBY:
            return
        factory = dependency.instance(IGuiLoader).entitiesFactory
        if factory.getSettings(PAGE_ALIAS) is None:
            factory.addSettings(ViewSettings(PAGE_ALIAS, HitsPageWindow, '', WindowLayer.SUB_VIEW,
                                             PAGE_ALIAS, ScopeTemplates.LOBBY_SUB_SCOPE))
        machine = dependency.instance(IAppLoader).getApp().stateMachine
        machine.addStateConfigurator(error_boundary('HitsPage: add the state', self._add_state))
        machine.addTransitionConfigurator(
            error_boundary('HitsPage: add the transition', _add_transition))

    def _on_load_view(self, event):
        if event.alias != PAGE_ALIAS:
            return
        app = dependency.instance(IAppLoader).getApp()
        app.loadView(event.loadParams, ctx=event.ctx, repository=self._repository,
                     mod_settings=self._settings, items=self._items, session=self._session,
                     scene=self._scene, files=self._files, atlas=self._atlas)

    def _add_state(self, machine):
        machine.addState(HitsPageState(self._scene))
