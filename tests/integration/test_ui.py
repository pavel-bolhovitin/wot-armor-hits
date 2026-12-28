# -*- coding: utf-8 -*-
"""The button and the page in the hangar, through the whole mod on the stubs of the client."""
from __future__ import absolute_import, division, print_function

import json
import sys

import pytest
from client_stubs import FOOTERS, GF_MOD_INJECT, MODS_LIST_API, FixedDict, StateMachine
from fakes import ARENA, MEDIUM, Mod, json_archive, whole_battle
from sagtary_armor_hits import config
from sagtary_armor_hits.app import App
from sagtary_armor_hits.ui.hits_page.hits_page import PAGE_ALIAS, HitsPageState

BUTTON = 'R.mods.sagtary_armor_hits.views.FooterButton'
FILES = 'coui://gui/gameface/mods/sagtary_armor_hits/FooterButton/FooterButton'
PAGE_STATE = 'subLayer/sagtaryArmorHits'
FOOTER_NAMES = [name for _, name in FOOTERS]


@pytest.fixture
def app(client, game_folder):
    app = App('2.0.0')
    yield app
    app.stop()


def in_mods_menu(game_folder, value):
    game_folder.join(config.SETTINGS_PATH).write(
        json.dumps({'showButtonInModsMenu': value}), ensure=True)


def messages(caplog):
    return [record.getMessage() for record in caplog.records]


def test_without_the_optional_mods_no_button(app, client):
    app.start()
    assert client.mods_list.entries == {}
    assert list(client.footer('LobbyFooter').children) == ['menu']


def test_the_entry_of_the_mods_list(app, client):
    client.install_mod(GF_MOD_INJECT)
    client.install_mod(MODS_LIST_API)
    client.language = 'ru'
    app.start()
    entry = client.mods_list.entries['sagtary_armor_hits']
    assert (entry['name'], entry['description'], entry['icon']) == (
        u'Armor Hits', u'Попадания по вам и ваши попадания в бою',
        'gui/maps/sagtary_armor_hits/icon.png')
    assert list(client.footer('LobbyFooter').children) == ['menu']
    entry['callback']()
    assert client.went_to == [PAGE_STATE]
    app.stop()
    assert client.mods_list.entries == {}


@pytest.mark.parametrize('mods, setting', [
    ([GF_MOD_INJECT], True), ([GF_MOD_INJECT, MODS_LIST_API], False)])
def test_the_footer_button(app, client, game_folder, mods, setting):
    for mod in mods:
        client.install_mod(mod)
    in_mods_menu(game_folder, setting)
    app.start()
    assert client.mods_list.entries == {}
    for name in FOOTER_NAMES:
        view = client.footer(name).children[BUTTON]
        view.load()
        model = view.getViewModel()
        assert model.values == ['Armor Hits', 'Hits received and dealt in battle']
        assert client.injected[-1] == (
            'SagtaryArmorHitsFooterButton', [FILES + '.css'], [FILES + '.js'])
        model.on_click({})
    assert client.went_to == [PAGE_STATE] * len(FOOTERS)
    app.stop()
    assert list(client.footer('LobbyFooter').children) == ['menu']


def test_the_page(app, client):
    app.start()
    client.initialize_lobby()
    client.initialize_lobby()
    settings = client.entities_factory.settings[PAGE_ALIAS]
    assert (settings.layer, settings.scope) == (3, 'lobbySubScope')
    machine = client.lobby_app.stateMachine
    state, = machine.states
    assert type(state) is HitsPageState
    assert machine.transitions == machine.states
    assert (state.STATE_ID, state.VIEW_KEY.alias) == (PAGE_STATE, PAGE_ALIAS)
    assert state.getNavigationDescription().title == u'Armor Hits'
    for alias in ('otherPage', PAGE_ALIAS):
        client.event_bus.handleEvent(FixedDict(
            eventType='viewEvent/loadView', alias=alias, loadParams=alias, ctx={}), 'lobby')
    (alias, kwargs), = client.lobby_app.loaded
    window = settings.clazz(settings.layer, **kwargs)
    assert (alias, window.layer) == (PAGE_ALIAS, 3)
    assert window.content.layout_id == 'R.mods.sagtary_armor_hits.views.HitsPage'


def page_state(client):
    state, = client.lobby_app.stateMachine.states
    return state


def open_page(client):
    """The view model of the page's view."""
    return opened_view(client).getViewModel()


def opened_view(client):
    """The page's view, loaded: the player went to the page, its state was entered."""
    client.initialize_lobby()
    page_state(client)._onEntered(None)
    client.event_bus.handleEvent(FixedDict(
        eventType='viewEvent/loadView', alias=PAGE_ALIAS, loadParams=PAGE_ALIAS, ctx={}), 'lobby')
    (_, kwargs), = client.lobby_app.loaded
    view = client.entities_factory.settings[PAGE_ALIAS].clazz(3, **kwargs).content
    view.load()
    return view


def test_the_page_shows_the_saved_battles(app, client, game_folder):
    archive = json_archive(game_folder.join(config.BATTLES_DIR))
    archive.save(Mod().handle(*whole_battle()))
    app.start()
    battle, = open_page(client).battle_selector.fields()['battles']
    assert (battle.fields()['id'], battle.fields()['resultText']) == (str(ARENA), 'Victory')


def test_a_battle_of_a_map_the_client_does_not_have(app, client, game_folder, caplog):
    saved = Mod().handle(*whole_battle())
    saved.arena_type_id = 99999
    json_archive(game_folder.join(config.BATTLES_DIR)).save(saved)
    app.start()
    page = open_page(client)
    battle, = page.battle_selector.fields()['battles']
    assert (battle.fields()['mapName'], battle.fields()['mapImage']) == ('', '')
    assert battle.fields()['vehicleName'] == 'T-34'
    assert len(page.hits_panel.fields()['hits']) == 4
    assert page.minimap.fields()['image'] == ''
    assert messages(caplog) == []


def test_a_battle_of_vehicles_the_client_does_not_have(app, client, game_folder, caplog):
    saved = Mod().handle(*whole_battle())
    for index, vehicle in enumerate(saved.vehicles):
        if vehicle.vehicle_descriptor == MEDIUM:
            saved.vehicles[index] = vehicle._replace(vehicle_descriptor='01ff01')
    json_archive(game_folder.join(config.BATTLES_DIR)).save(saved)
    app.start()
    page = open_page(client)
    hits = [hit.fields() for hit in page.hits_panel.fields()['hits']]
    assert (len(hits), hits[0]['vehicleName'], hits[0]['playerName']) == (4, '', 'Enemy')
    assert messages(caplog) == ['read the vehicle 01ff01 failed']


def test_the_page_shows_the_battles_of_the_session(app, client):
    app.start()
    assert open_page(client).battle_selector.fields()['battles'] == []
    client.play_battle()
    battle, = open_page(client).battle_selector.fields()['battles']
    assert battle.fields()['id'] == str(client.avatar.arenaUniqueID)
    assert battle.fields()['resultText'] == 'Victory'


def test_the_page_shows_more_battles(app, client, game_folder):
    archive = json_archive(game_folder.join(config.BATTLES_DIR))
    for index in range(config.BATTLES_IN_MEMORY + 2):
        saved = Mod().handle(*whole_battle())
        saved.arena_unique_id = 100 + index
        archive.save(saved)
        game_folder.join(config.BATTLES_DIR, 'battle_%d.json' % (100 + index)).setmtime(index)
    app.start()
    selector = open_page(client).battle_selector
    assert (len(selector.fields()['battles']), selector.fields()['moreText']) == (
        config.BATTLES_IN_MEMORY, 'Show More (2)')
    selector.onShowMore()
    ids = [battle.fields()['id'] for battle in selector.fields()['battles']]
    assert (len(ids), ids[-2:], selector.fields()['moreText']) == (
        config.BATTLES_IN_MEMORY + 2, ['101', '100'], '')


def test_the_page_shows_the_hits_of_the_selected_battle(app, client, game_folder):
    saved = Mod().handle(*whole_battle())
    saved.arena_unique_id = 42
    json_archive(game_folder.join(config.BATTLES_DIR)).save(saved)
    app.start()
    client.play_battle()
    page = open_page(client)
    selector, panel = page.battle_selector, page.hits_panel
    assert selector.fields()['selectedId'] == str(client.avatar.arenaUniqueID)
    assert [hit.fields()['time'] for hit in panel.fields()['hits']] == ['3:01', '3:02', '3:15']
    selector.onSelect({'id': '42'})
    assert len(panel.fields()['hits']) == 4
    panel.onSideFilter({'id': 'dealt'})
    panel.onResultFilter({'id': 'damage'})
    panel.onHit({'index': 1})
    panel.onStep({'delta': 1})
    assert (len(panel.fields()['hits']), panel.fields()['selectedHit']) == (2, 0)


def test_the_page_shows_the_chosen_hit_in_the_hangar(app, client):
    app.start()
    client.play_battle()
    page = open_page(client)
    assert client.camera_system.pitch_limits == (-1.5, 1.5)
    page.hits_panel.onHit({'index': 1})
    page.hits_panel.onResultFilter({'id': 'blocked'})
    page.scene.onMoveSpace({'dx': 3, 'dy': -2, 'dz': 0})
    page.scene.onMouseOver3dScene({'isOver3dScene': True})
    page_state(client)._onExited()
    page.hits_panel.onHit({'index': 0})
    assert [vehicle if vehicle in ('own', None) else vehicle[:2]
            for vehicle in client.hangar_space.loaded] == [
        ('preview', 5121), ('preview', 1297), None, 'own']
    assert client.camera_system.pitch_limits == (-1.4, -0.07)
    assert [ctx for event, ctx, _ in client.event_bus.handled
            if event == 'cameraRelatedEvents/lobbyViewMouseMove'] == [
        {'dx': 3.0, 'dy': -2.0, 'dz': 0.0}]


def test_the_page_shows_the_chosen_hit_on_the_minimap(app, client):
    app.start()
    page = open_page(client)
    assert page.minimap.fields()['image'] == ''
    client.play_battle()
    page = open_page(client)
    minimap = page.minimap.fields()
    assert minimap['image'] == 'img://gui/maps/icons/map/99_poland.png'
    assert [vehicle.fields()['side'] for vehicle in minimap['vehicles']][-2:] == [
        'enemy', 'recorder']
    page.hits_panel.onSideFilter({'id': 'received'})
    page.hits_panel.onResultFilter({'id': 'ricochet'})
    assert (page.hits_panel.fields()['hits'], minimap['vehicles']) == ([], [])


def test_the_page_shows_the_details_of_the_chosen_hit(app, client):
    app.start()
    client.play_battle()
    view = opened_view(client)
    details = view.getViewModel().hit_details.fields()
    assert details['isVisible']
    assert [vehicle.fields()['role'] for vehicle in details['vehicles']] == ['Shooter', 'Target']
    armor = [section for section in details['sections'] if section.fields()['kind'] == 'armor']
    assert armor[0].fields()['valueText'] == u'\u2014'
    tooltip = FixedDict(contentID=details['tooltipContentId'],
                        getArgument={'vehicle': 1.0, 'module': 0.0}.get)
    assert view.createToolTip(tooltip)['specialAlias'] == 'module'
    assert view.createToolTip(FixedDict(contentID=0)) == 'simple tooltip'
    page = view.getViewModel()
    page.hits_panel.onSideFilter({'id': 'received'})
    page.hits_panel.onResultFilter({'id': 'ricochet'})
    assert not page.hit_details.fields()['isVisible']


def test_the_page_shows_the_chosen_overlay_on_the_vehicle_of_the_hit(app, client, game_folder):
    app.start()
    client.play_battle()
    page = open_page(client)
    select = page.overlay_select.fields()
    assert (select['title'], select['selectedId']) == ('Overlay type', 'penetration')
    assert [item.fields() for item in select['items']] == [
        {'id': 'no_armor', 'label': 'No overlay'}, {'id': 'nominal', 'label': 'Nominal armor'},
        {'id': 'penetration', 'label': 'Penetration chance'}]
    page.hits_panel.onHit({'index': 2})
    page.overlay_select.onSelect({'id': 'nominal'})
    client.run_callbacks()
    assert page.overlay_select.fields()['selectedId'] == 'nominal'
    assert json.loads(game_folder.join(config.SETTINGS_PATH).read())['armorOverlay'] == 'nominal'
    page_state(client)._onExited()
    preview_overlays = [game_object.overlays for game_object in client.hangar_space.game_objects]
    assert preview_overlays == [[], [True, 'off', False, 'off'], []]
    assert client.shell_params == [(1802, 3), (1034, 3)]


def test_the_camera_buttons(app, client):
    app.start()
    client.play_battle()
    page = open_page(client)
    buttons = page.camera_buttons
    assert buttons.fields() == {'isShooterView': False, 'shooterViewLabel': 'Shooter view',
                                'resetLabel': 'Reset'}
    client.run_callbacks()
    flights = [move for move in client.camera_system.moves if 'targetPos' in move]
    assert len(flights) == 1
    # The sight's dot, a ball at a position, only in the shooter view.
    assert not [shape for shape in client.drawn if 'position' in shape.set]
    buttons.onShooterView()
    assert buttons.fields()['isShooterView'] is True
    buttons.onResetCamera()
    client.run_callbacks()
    flights = [move for move in client.camera_system.moves if 'targetPos' in move]
    assert len(flights) == 3 and flights[1] == flights[2] != flights[0]
    assert len([shape for shape in client.drawn if 'position' in shape.set]) == 1
    page_state(client)._onExited()
    assert client.callbacks == {}
    assert open_page(client).camera_buttons.fields()['isShooterView'] is True


def test_the_page_opens_with_the_overlay_chosen_before(app, client, game_folder):
    game_folder.join(config.SETTINGS_PATH).write('{"armorOverlay": "no_armor"}', ensure=True)
    app.start()
    client.play_battle()
    page = open_page(client)
    assert page.overlay_select.fields()['selectedId'] == 'no_armor'
    page_state(client)._onExited()
    assert [game_object.overlays for game_object in client.hangar_space.game_objects] == [
        [], [], []]


def test_without_battles_the_hangar_is_empty(app, client):
    app.start()
    open_page(client)
    page_state(client)._onExited()
    assert client.hangar_space.loaded == [None, 'own']


def test_escape_closes_the_page(app, client):
    app.start()
    page = open_page(client)
    page.onClose()
    assert sys.modules['gui.lobby_state_machine.states'].went_back == [PAGE_STATE]


def test_the_page_turns_a_setting_over(app, client, game_folder):
    app.start()
    page = open_page(client)
    page.settings_menu.onToggle({'key': 'show_friendly_fire'})
    settings = json.loads(game_folder.join(config.SETTINGS_PATH).read())
    assert settings['showFriendlyFire'] is True
    assert page.settings_menu.fields()['items'][1].fields()['isOn'] is True
    page.settings_menu.onSaving({'group': 'random', 'saving': 'off'})
    settings = json.loads(game_folder.join(config.SETTINGS_PATH).read())
    assert settings['battleModes']['random'] == 'off'


def test_the_page_saves_the_selected_battle_and_deletes_all(app, client, game_folder):
    # A battle of the mod before 2.0.0 stays.
    old = game_folder.join('mods/sagtary_armor_hits/hits/hits_1.json')
    old.write('{', ensure=True)
    battles = game_folder.join(config.BATTLES_DIR)
    saved = Mod().handle(*whole_battle())
    saved.arena_unique_id = 42
    json_archive(battles).save(saved)
    app.start()
    client.play_battle()
    page = open_page(client)
    menu = page.settings_menu
    assert (menu.fields()['canSave'], menu.fields()['canDelete']) == (True, True)
    menu.onSave()
    played = 'battle_%d.json' % client.avatar.arenaUniqueID
    assert sorted(path.basename for path in battles.listdir()) == sorted([
        'battle_42.json', played])
    assert client.messages[-1][0] == u'Armor Hits: battle saved to %s' % battles.join(played)
    menu.onDelete()
    assert (battles.listdir(), old.check()) == ([], True)
    assert (page.battle_selector.fields()['battles'], page.hits_panel.fields()['hits']) == ([], [])
    assert (menu.fields()['canSave'], menu.fields()['canDelete']) == (False, False)
    assert client.messages[-1][0] == u'Armor Hits: battles deleted'
    menu.onOpenModPage()
    assert client.opened_links == ['https://wgmods.net/8076/']


def test_the_page_only_in_the_lobby(app, client):
    app.start()
    client.event_bus.handleEvent(FixedDict(eventType='appLifeCycle/initializing', ns='battle'))
    assert client.entities_factory.settings == {}
    app.stop()
    client.initialize_lobby()
    assert client.entities_factory.settings == {}
    assert client.lobby_app.stateMachine.states == []


def test_errors_go_to_game_log_and_the_hangar_works(app, client, caplog, monkeypatch):
    client.install_mod(GF_MOD_INJECT)
    client.install_mod(MODS_LIST_API)
    app.start()
    monkeypatch.setattr(HitsPageState, 'goTo', classmethod(lambda cls: 1 / 0))
    client.mods_list.entries['sagtary_armor_hits']['callback']()
    client.initialize_lobby()
    monkeypatch.setattr(client.camera_system, 'isCameraSwitching', lambda: 1 / 0)
    page_state(client)._onEntered(None)
    monkeypatch.setattr(StateMachine, 'addState', lambda self, state: 1 / 0)
    client.initialize_lobby()
    assert client.lobby_app.stateMachine.transitions == []
    assert messages(caplog) == ['open the page failed', 'HitsPage: open the scene failed',
                                'HitsPage: add the state failed',
                                'HitsPage: add the transition failed']


def test_the_footer_button_fails_and_the_footer_works(app, client, caplog, monkeypatch):
    client.install_mod(GF_MOD_INJECT)
    app.start()
    footer = sys.modules[FOOTERS[0][0]].LobbyFooter
    monkeypatch.setattr(footer, 'setChildView', lambda self, resource_id, view: 1 / 0)
    assert list(client.footer('LobbyFooter').children) == ['menu']
    assert messages(caplog) == ['LobbyFooter._initChildren failed']


def remove_module(monkeypatch, module, name):
    # None in sys.modules makes the import of the module an ImportError.
    monkeypatch.setitem(sys.modules, module, None)


def remove_class(monkeypatch, module, name):
    monkeypatch.delattr(sys.modules[module], name)


def remove_method(monkeypatch, module, name):
    monkeypatch.delattr(getattr(sys.modules[module], name), '_initChildren')


@pytest.mark.parametrize('remove', [remove_module, remove_class, remove_method])
@pytest.mark.parametrize('skipped', FOOTERS, ids=FOOTER_NAMES)
def test_a_footer_not_in_this_client_is_skipped(
        app, client, caplog, monkeypatch, skipped, remove):
    client.install_mod(GF_MOD_INJECT)
    remove(monkeypatch, *skipped)
    app.start()
    assert messages(caplog) == ['add the button to %s failed' % skipped[1]]
    others = [name for name in FOOTER_NAMES if name != skipped[1]]
    for name in others:
        view = client.footer(name).children[BUTTON]
        view.load()
        view.getViewModel().on_click({})
    assert client.went_to == [PAGE_STATE] * len(others)


def test_without_any_footer_the_mod_starts(app, client, caplog, monkeypatch):
    client.install_mod(GF_MOD_INJECT)
    for module, name in FOOTERS:
        remove_module(monkeypatch, module, name)
    app.start()
    assert messages(caplog) == ['add the button to %s failed' % name for name in FOOTER_NAMES]
    client.initialize_lobby()
    assert page_state(client) is not None
