"""HitsPage: the mod's page over the 3D hangar, built like the client's vehicle armor page.

- The window: the Scaleform view setting PAGE_ALIAS, a Gameface window (WindowImpl) in the sub view
  layer. Its content is HitsPageView, the layout R.mods.sagtary_armor_hits_v2.views.HitsPage
  (res/gui/gen_resources/sagtary_armor_hits_v2.json). The view gives each component of the page
  its part of the view model (HitsPageModel) and its data, through the component's presenter.
- The state: HitsPageState, a page of the lobby navigation (child of SubScopeSubLayerState).
  Entering it fires LOAD_VIEW for PAGE_ALIAS, and HitsPage loads the window (App.loadView), as the
  client's package business handlers do.
- The state has no LobbyStateFlags.HANGAR flag, so the lobby shows the page header: the hangar
  button, which closes the page, the page's title, the wallet.
- The page supports the full screen mode (HitsPage.js): the lobby draws its header and footer over
  it, not as opaque bars around it. The page is transparent, so the hangar shows through it.

The window's setting, the state and its transition are put into the lobby app each time it
initializes.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import WindowFlags, WindowLayer
from gui.app_loader.settings import APP_NAME_SPACE
from gui.impl.gen import R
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
from ..texts import NAME
from .battle_selector import BattleSelectorPresenter
from .hits_page_model import HitsPageModel

# The alias of the page's Scaleform view setting.
PAGE_ALIAS = 'sagtaryArmorHitsV2Page'


class HitsPageView(ViewComponent):
    """The page: the battle selector for now."""

    def __init__(self, repository):
        super(HitsPageView, self).__init__(R.mods.sagtary_armor_hits_v2.views.HitsPage(),
                                           HitsPageModel)
        self._repository = repository

    def _onLoading(self, *args, **kwargs):
        super(HitsPageView, self)._onLoading(*args, **kwargs)
        error_boundary('HitsPage: show the battles', self._show)()

    def _show(self):
        battles = battle_list(self._repository.all())
        BattleSelectorPresenter(self.getViewModel().battle_selector).show(battles)


class HitsPageWindow(WindowImpl):
    """The page's window; the client makes it with the arguments of App.loadView."""

    def __init__(self, layer, repository, **kwargs):
        super(HitsPageWindow, self).__init__(
            content=HitsPageView(repository), wndFlags=WindowFlags.WINDOW, layer=layer)


@SubScopeSubLayerState.parentOf
class HitsPageState(SFViewLobbyState):
    """The page in the lobby navigation."""

    STATE_ID = 'sagtaryArmorHitsV2'
    VIEW_KEY = ViewKey(PAGE_ALIAS)

    def getNavigationDescription(self):
        return LobbyStateDescription(title=NAME)


def _add_state(machine):
    machine.addState(HitsPageState())


def _add_transition(machine):
    machine.addNavigationTransitionFromParent(machine.getStateByCls(HitsPageState))


class HitsPage(object):
    """Puts the page into the client and opens it; the page shows the repository's battles."""

    def __init__(self, repository):
        self._repository = repository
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

    @staticmethod
    def _on_app_initializing(event):
        if event.ns != APP_NAME_SPACE.SF_LOBBY:
            return
        factory = dependency.instance(IGuiLoader).entitiesFactory
        if factory.getSettings(PAGE_ALIAS) is None:
            factory.addSettings(ViewSettings(PAGE_ALIAS, HitsPageWindow, '', WindowLayer.SUB_VIEW,
                                             PAGE_ALIAS, ScopeTemplates.LOBBY_SUB_SCOPE))
        machine = dependency.instance(IAppLoader).getApp().stateMachine
        machine.addStateConfigurator(error_boundary('HitsPage: add the state', _add_state))
        machine.addTransitionConfigurator(
            error_boundary('HitsPage: add the transition', _add_transition))

    def _on_load_view(self, event):
        if event.alias != PAGE_ALIAS:
            return
        app = dependency.instance(IAppLoader).getApp()
        app.loadView(event.loadParams, ctx=event.ctx, repository=self._repository)
