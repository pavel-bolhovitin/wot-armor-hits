# Architecture

## Repository

```
build.py                      build the .wotmod, optionally install it
src/gui/mods/                 Python sources, packed to res/scripts/client/gui/mods/ as .pyc
  mod_sagtary_armor_hits.py   entry point: the game imports it and calls init() / fini()
  sagtary_armor_hits/         code of the mod
  mod_sagtary_armor_hits_v2.py, sagtary_armor_hits_v2/   version 2, a mod of its own (Version 2)
resources/                    packed to res/ as they are
  gui/gen_resources/            declarations of the mod's own R.mods.sagtary_armor_hits.* resources
  gui/gameface/mods/sagtary_armor_hits/   Gameface pages, scripts and styles
    HitsView/                   the hits screen's page
      common/                   helpers its scripts share
      components/<Name>/        a part of the page or a reusable piece: its script and its styles
  gui/maps/sagtary_armor_hits/  images
docs/                         notes
tests/                        tests of version 2, run by build.py
tools/                        tools for version 2's trace files
requirements-dev.txt, setup.cfg   development tools (.venv, Python 2.7) and their settings
```

The game loads every `gui/mods/mod_*.pyc` and then calls its `init()`; `fini()` runs when the client shuts down.
The entry module only wires the parts together; the code is in the package. The mod loads whole or not at all: an error out of its import (other than an `ImportError`) would close the client, so the entry module catches any error of the package's import and of making the parts, logs it, and `init()` and `fini()` then do nothing. The import changes nothing in the client: no module of the package changes the client at import, and the parts' constructors only set their own fields; a part changes the client in its `install()`, called from `init()`. The mod starts whole or not at all too: a failure in `init()` is logged and the parts started are stopped again, as an error out of `init()` would close the client (the game quits on it). `fini()` stops each part on its own, so one failure does not keep the others on.

Everything in `res/` is shared by the game and all mods, so this mod keeps its files in folders of its own:
`gui/mods/sagtary_armor_hits/`, `gui/maps/sagtary_armor_hits/`, `gui/gameface/mods/sagtary_armor_hits/`. The
declaration file is `gui/gen_resources/sagtary_armor_hits.json`: a file with the name of a client one replaces it.

## Package `sagtary_armor_hits`

Now. The parts depend one way: the entry module wires them; `views/` uses `data/`; `data/` knows nothing of the UI.
The objects are made in the entry module and given to the parts that use them (a `BattleStore` to `HitsScreen`,
which gives it to the window with the keyword arguments of `App.loadView`), so there is no shared state in modules.

Core:

| Module             | Does                                                                         |
|--------------------|------------------------------------------------------------------------------|
| `config.py`        | ids, resource paths, texts, limits, the battle files folder `BATTLE_FILES_DIR` |
| `lang.py`          | texts in the client language                                                 |
| `settings.py`      | user settings from `mods/configs/sagtary_armor_hits/config.json`; `ModSettings` keeps them for the mod and writes the file when the settings menu changes one |
| `optional_mods.py` | the optional third-party mods, or `None` when not installed: OpenWG Gameface (`gfModInject`), ModsList API (`modsListApi`) |

Data, without UI (`data/`):

| Module                    | Does                                                                         |
|---------------------------|------------------------------------------------------------------------------|
| `data/record.py`          | `Record`: a plain data object with fields and defaults (`FIELDS`) and nested records (`NESTED`), the kind of a field that is `None` until known when it is not a whole number (`KINDS`), written to and read from a dict; the base of `Battle` and `Hit` |
| `data/hits.py`            | hits of a battle: `ReceivedHit` and `DealtHit` on a common `Hit` (shell kind, premium shell, caliber, damage, its two vehicles as they were at the hit by their index in the battle's vehicle catalog (`shooterVehicleIndex`, `targetVehicleIndex`; the same team is a hit on an ally, `Battle.isAllyHit`), its snapshot by its index in the battle's snapshots (`snapshotIndex`), the target's pose as `VehiclePose` (turret yaw, gun pitch), all the points the shell hit as `HitPoint`s (part index, the shell's way, the effect and the hit type by their client names; the hit effects and the points on the chassis, hull, turret and gun to draw worked out from them), where a splash's shell burst in the hit vehicle's chassis space, the shell's exact direction at the first point from its tracer, the distance between the vehicles; the state of the gun's mechanic at the shot (`mechanicShotMode`, a `BATTLE_LOG_MECHANIC_SHOT` name; the screen shows it as `shellMode`, standard or calibrated); its result: damage, else like the client's armor tooltip by the last point's effect: blocked, ricochet, no damage); a received hit also has what the shell did to the player's vehicle as `DamagedDevice`s by the client's names: damage info code, extra, and as `HitCrit`s from its crits mask: kind, device kind; a dealt hit also has the count of modules and crew it damaged |
| `data/hit_parser.py`      | the rules that make the hits from the server's calls, without reading the client: whose hit it is, a shell's hit from its decoded points, a splash, what the battle events (the mechanic shot mode among it, only from a shell's event) and the damage info add (`HitPairing`: an event and a hit of the same vehicle within 1.5 s are one hit), the mechanic shot mode of the player's shell without an event by the gun's shell params switcher (`switcherShotMode`), the hit's tracer (`Tracers`: the shooter's one that ended just before the hit at its point, `PlayerAvatar.stopTracer` or `explodeProjectile`, else the one in flight whose way passes the point nearest), the shell's direction at the first point from it, where the shell was fired and its direction then (`shotStart`, `shotVector`; without a tracer only the horizontal direction, at height 0, from the way through the armor or the hit's heading) |
| `data/vehicle_catalog.py` | the battle's vehicle catalog (`Battle.vehicleCatalog`), which the battle and its hits refer to by index (`playerVehicleIndex`, `shooterVehicleIndex`, `targetVehicleIndex`; `Battle.vehicle`): each vehicle of each player the battle met (the player's own ones, when the battle starts and when one changes, and the two of each hit), once, as a `CatalogVehicle` (`battlePlayerId`, the client's arena `vehicleID`: the player in the battle, the same through respawns; player; clan tag, `''` for none; team; platoon, the client's number of it in the team, its arena data provider's `squadIndex`, 0 for none; compact descriptor); the player's data are the same on all the player's vehicles: they come again with each vehicle met and whenever the arena tells a player changed (`withPlayersNow`: a platoon made in the battle by an invitation, a name or a clan tag the fog of war hid), never as one more vehicle, and a value not known or empty never takes the place of one met before; `withVehicle` finds or adds one by the player and the descriptor, which `playerVehicle` always takes from the arena's list (the player's own vehicle with its optional devices, which only the list has) and from the vehicle entity only when the list has none, so a vehicle has one descriptor; in the fog of war a vehicle met without a descriptor is the player's one met last, and the player's vehicle without one gets it when the client tells it |
| `data/snapshots.py`       | the battle's snapshots (`Battle.snapshots`), one for each hit, for the minimap: when it was taken (`time`, the hit's: seconds since the battle started by the client's clock of the server, `BigWorld.serverTime`, as the server's calls tell no time); its hits (`hits`, `SnapshotHit`: of any shooter on any target, their shooter and target by their index in the vehicle catalog, the shot's own data, never the vehicles' positions (the shooter may have moved since it fired): where the shell was fired, `shotStartPosition`, its tracer's start, and its direction then, `shotVector`, its tracer's start velocity, without a tracer the horizontal direction at height 0 from a direction at the hit, `null` when not known; now the one hit it was taken for, which `receivedHits` or `dealtHits` has as well); each vehicle the client knew of at the hit, alive, as a `SnapshotVehicle` with the same fields for all, `None` for what is not known (its index in the vehicle catalog; where it was in the world and where from, `PositionSource`: `visible`, the client saw it, exact, or `minimap`, the arena's positions only, rough; the world headings of its hull and turret when the client saw it; the camera's heading on the player's vehicle); the minimap places them by the map's bounding box in the client, so a snapshot keeps none |
| `data/hit_collector.py`   | `HitCollector`: adds the received and dealt hits to the battle in the `BattleStore` from `Vehicle.showDamageFromShot` and `showDamageFromExplosion`, the hit's two vehicles to the battle's vehicle catalog first, then the hit's snapshot: each vehicle the client knows of, as its minimap finds it (the vehicle's entity, else `arena.positions`), to the catalog too; the player's shell params switcher, `ShellParamsSwitcherController` (`publicStatus`), for the mechanic shot mode of a shell without a battle event; the crits of a dealt hit, a premium shell and the mechanic shot mode from the client's battle events, `PlayerAvatar.onBattleEvents`; the damaged modules from `PlayerAvatar.showVehicleDamageInfo`; the crits of a received hit from its crits mask, `PlayerAvatar.showOwnVehicleHitDirection`; the tracers from `PlayerAvatar.showTracer` and where they ended from `stopTracer` and `explodeProjectile`; the heading of a received hit (`showOwnVehicleHitDirection`) for the shot's direction of its snapshot's hit when it has none; reads the client at each call (decoded points, arena, positions) for `hit_parser.py` |
| `data/hooks.py`           | `ClientHooks`: wraps each client method the server calls once, for all its listeners (the debug record, the hit collector); a listener gets each call (`Call`: entity, arguments by name) before the client's method; the method is put back after its last listener |
| `data/battle_modes.py`    | the client's battle types in groups by skill (random, competitive, training, fun, other: the types of no group) and how each group's battles are kept (`battleModes`: off, session, file) |
| `data/battles.py`         | battles of the session in memory: `Battle` (fields with defaults in `FIELDS`), `BattleStore` (newest first, up to `BATTLES_LIMIT`, `onChanged`), `BattleCollector` (adds the battle on `onAvatarReady`, battles and replays, with the vehicle the player enters it with (`playerVehicleIndex`), each vehicle the player gets later to its vehicle catalog on `arena.onVehicleUpdated`: it can change within a battle, the catalog's players their data again on `onVehicleUpdated`, `onVehicleAdded` and `onNewVehicleListReceived`, and its winner on `onRoundFinished`, or later from the battle results in the service channel, `onChatMessageReceived`, when the player left before the end; `onResultReceived`, and the battle's file is saved again) |
| `data/client_names.py`   | names of vehicles and maps by their ids from the client caches, in the client language; a battle keeps only the ids (`battleId`, `mapId`, `gameplayId`, `battleType`; `vehicleId` from the first bytes of `vehicleDescriptor`), so a battle from a file shows in the current client language |
| `data/battle_file.py`     | a battle written to a JSON file and read back (`BattleFiles`), for the file buttons (reports): one file `hits_<battleId>.json` per battle, written over when saved again; loading reads all `hits_*.json` of the folder, but for a file whose `battleId` is not a number (a file can come from another player, and the id names the battle's file), and a battle's file is written only inside the folder; a file that cannot be read, is over 20 MB or has no sane start time is skipped alone, the others are read; a file is the fields of one `Battle`, minified, with `formatVersion` (its layout), `appVersion` (the mod that wrote it) and `exportTime`; a file of an old format is converted when read and never written over, its battle keeps the format of its file |
| `data/battle_file_check.py` | the checks of a battle file, one for all formats, as a file of an old format is converted first: a value is taken only when it is of the kind of its field's default (`Record.FIELDS`) or, for a field `None` until known, of its kind in `Record.KINDS`, else the field gets its default, so a new field's default also tells what a file may have there; the limits of a file (its size, its lists, numbers, positions), the battle id and the start time |
| `data/migrations/`        | the converters of the old battle file formats, one file a step (`v1_to_v2.py`, `v2_to_v3.py`, `v3_to_v4.py`), JSON data in and out, in memory only; they import nothing of the mod, so the mod's code knows only the latest format; what cannot be converted gets its default |
| `data/debug_recorder.py`  | debug record of every server call about shots and damage, a JSON Lines file per battle in `mods/sagtary_armor_hits/debug/`; on only with the `debug` setting (`mods/configs/sagtary_armor_hits/config.json`, read when the client starts) |

UI (`views/`), a package per screen or button. The view models, the data the Gameface pages read, are apart in
`views/models/`, like the client's `gui/impl/gen/view_models`; they hold no logic, the views and presenters fill them.

| Module                                    | Does                                                         |
|-------------------------------------------|--------------------------------------------------------------|
| `views/hits/hits_screen.py`               | puts the hits screen into the client: the view setting, the lobby state and its transition; loads the view with the `BattleStore` |
| `views/hits/hits_state.py`                | lobby state of the screen: a page of the lobby navigation, the armor page scene and camera |
| `views/hits/hits_view.py`                 | window and Gameface view of the screen: the full screen page, the mouse over the scene, the panel presenters; they start whole or not at all (a failure stops the ones started, the failed one too), each stops on its own |
| `views/hits/battle_selector.py`           | presenter of the battle selector: fills its model from the `BattleStore`, keeps the selected battle (`onBattleSelected`), tells the page when it is from a file of an old format (a note at the top of the screen) |
| `views/hits/hits_panel.py`                | presenter of the hits panel: the received and dealt hits of the selected battle in one list in the battle's order, the filter of sides and results (kept for the session), the chosen hit (`onChanged`, `selection`, `shownHits`); the icon of the shell's mode (standard or calibrated) in a column of its own, only for a battle with a known mode |
| `views/hits/hangar_vehicle.py`            | presenter of the hangar vehicle: the vehicle the panel shows the hits on, as the client's preview vehicle |
| `views/hits/hangar_camera.py`             | the hangar camera of the screen, the one place that works with it: the subhangar groups that switch to the armor camera (`armorCameraConfig`); `HangarCamera` keeps the client's camera system, turns the camera's collisions off and widens its pitch limits while the screen is open (so it goes under the floor and looks from below; put back when the screen closes), moves it for the shooter view and back, and passes it the page's mouse |
| `views/hits/settings_menu.py`             | presenter of the settings menu: the mod's settings (hits on allies, the lobby button's place, the debug record), how the battles of each group of modes are kept (off, session, file), and the file buttons, opened by the gear right of the battle selector; a click writes the settings file (`settings.ModSettings`) |
| `views/hits/hit_lines.py`                 | presenter of the hit lines: the chosen hit's way (`Way`: lead, pieces on, ricochet's way out, splash) in the 3D scene over the hangar vehicle, turned to the hit's pose (turret yaw, gun pitch) first |
| `views/hits/hit_way.py`                   | the look of a hit's way: a solid white line to the first point, white dashes after a ricochet or spaced armor, at the line's start a white dot and rings as a cone back towards the shooter |
| `views/hits/scene_lines.py`               | shapes in the 3D scene drawn every frame with the client's debug drawer (`DebugDrawer`), over the armor overlay: tubes, dashed tubes (with gaps), spheres, rings; shapes that follow the vehicle's parts are put again before every frame (`follow`) |
| `views/hits/overlay_panel.py`             | presenter of the overlay panel: the armor page's three overlay types (client texts) and the client's armor overlay on the hangar vehicle; the page shows them as a select in the scene panel, the title over its list |
| `views/hits/shot_panel.py`                | presenter of the shot panel: the chosen hit's shooter and target cards (vehicle; icons of the shooter's gun and shell, the hit's shell mode in the shell icon's top right corner, the target's turret and gun, with the client's module and shell tooltips), result, and sections (damage, penetration, armor and angle counted in the garage, distance, modules and crew: on a hit on the player's vehicle that damaged some, laid out like the battle damage panel with its icons copied into `gui/maps/sagtary_armor_hits/modules/`: the vehicle's module kinds in two columns, an abstract tank between them with its 2 or 4 tracks or its wheels, its crew members in a row under them; what that shot damaged by the hit's crits mask framed in its state, the exact track, wheel or crew member by its damage info, the rest dim, and a note that it is this shot's damage only) |
| `views/hits/armor_tooltip.py`             | presenter of the armor tooltip: the client's armor page tooltip (`ArmorTooltipWindow`) for the armor under the mouse, with the chosen hit's shell |
| `views/hits/scene_panel.py`               | presenter of the scene panel at the bottom: lines of all shown hits on the chosen hit's vehicle (received side only) or of the chosen one, the shooter view (camera along the shell), the camera's reset; the page shows them as icons beside the overlay select, all on one plate with no plate or frame of their own (a toggle: its icon over a short line, both dim white when off, amber when on), icons the mod's, in `gui/maps/sagtary_armor_hits/scene/`, their names in the client's text tooltips (`HitsView.getTooltipData`), the select with none |
| `views/hits/mod_page.py`                  | presenter of the mod page card, the mod's one link in the game: the red bug right of the settings (the page's bug button) opens a card with a line for bugs and ideas (their links are on the page), a line for the like, and a button that opens `MOD_PAGE_URL` (WGMods) in the system browser, as the client opens its external links (`IExternalLinksController.open`); the button shows the site's domain under its label; the icons are the mod's, in `gui/maps/sagtary_armor_hits/modPage/` |
| `views/hits/minimap.py`                   | presenter of the minimap: the selected battle's map at the bottom of the hits panel, the client's map seen from above (`gui/maps/icons/map/<map>.png`, as on its maps training page, or the gameplay's own one in `map/<gameplay>/`, which the client's lobby minimap takes first); hidden when the client has no such image of the map; the vehicles of the chosen hit's snapshot on it, placed by the map's bounding box (`ArenaType.g_cache[arenaTypeId].boundingBox`, as `MinimapLobby` does: x right, z up), each the player's, an ally's or an enemy's by the vehicle catalog, with its icon of the client's battle atlas (`gui/flash/atlases/battleAtlas.xml` read once: the place of each icon in `battleAtlas.dds`): the player's arrow `PersonalArrowEntry` turned to the hull's heading, the others `<class>_ally_green` and `<class>_enemy_red`; none for an unknown class; drawn heavy, medium, SPG, tank destroyer, light, the player's last, on top; each with its turret's heading when the client saw it (the snapshot's `turretYaw`) |
| `views/hits/file_buttons.py`              | presenter of the file buttons: save the chosen battle to its file, load all the battle files into the `BattleStore`; the result is a system message with the path |
| `views/lobby_button/lobby_button.py`      | the hangar button that opens the screen; picks one of the two below |
| `views/lobby_button/mods_list_entry.py`   | entry in the ModsList API mods list (optional)               |
| `views/lobby_button/footer_button.py`     | button of its own in the hangar footer, next to the game menu button |
| `views/models/hits_view_model.py`         | view model of the hits screen, with the ids of the client's tooltip the page asks for |
| `views/models/battle_selector_model.py`   | view models of the battle selector and of a battle in its list |
| `views/models/footer_button_model.py`     | view model of the footer button                              |
| `views/models/hits_panel_model.py`        | view models of the hits panel, its hits and the lines of its filter's menu |
| `views/models/file_buttons_model.py`      | view model of the file buttons (commands only)               |
| `views/models/overlay_panel_model.py`     | view models of the overlay panel and its types               |
| `views/models/shot_panel_model.py`        | view models of the shot panel: vehicle cards, modules, sections and their lines, the cells of modules and crew, the tank's tracks or wheels |
| `views/models/scene_panel_model.py`       | view model of the scene panel                                |
| `views/models/mod_page_model.py`          | view model of the mod page card                              |
| `views/models/minimap_model.py`           | view model of the minimap: image, title, the battle atlas's texture, the vehicles of the chosen hit (`MinimapVehicleModel`: x and y as parts of the image's side, kind, the icon's place in the atlas, its anchor, its turn, the turret's heading) |

## Lobby button

ModsList API is optional; the footer button is the main one.

| Installed                                                 | Button                              |
|-----------------------------------------------------------|-------------------------------------|
| OpenWG Gameface                                           | button in the hangar footer         |
| OpenWG Gameface, ModsList API, `showButtonInModsMenu` on  | entry in the ModsList API mods list |
| OpenWG Gameface, ModsList API, `showButtonInModsMenu` off | button in the hangar footer         |
| neither                                                   | no button, a warning in `game.log`  |

ModsList API needs OpenWG Gameface itself, so there is no case with ModsList API alone. `showButtonInModsMenu` is in
the user settings file (see README).

The footer button uses the client's own API where there is one:

- Since client 2.4.1 the client reads `gui/gen_resources/*.json` of all packages into the `R` tree, so the layout
  is `R.mods.sagtary_armor_hits.views.FooterButton`.
- The view is a `ViewComponent`, added as a child view of the footer in `LobbyFooter._initChildren` (and of the
  footers of the modes: Comp7, Comp7 Light, Last Stand, Battle Royale).

The client has no API to put an element into the footer page: the footer script draws only its own children, by
name. So `FooterButton.js` is loaded into the footer page by OpenWG Gameface (`gf_mod_inject`: it replaces the
client's `gui/gameface/js/index.js`, which every Gameface page loads). The script puts the button before the menu
button and calls the view model's `onClick` command. ModsList API and Aslain's Mod Menu add their buttons the same
way.

## Hits screen

The screen is built like the client's vehicle armor page (Vehicle Hub, `VehicleHubWindow`):

- a Scaleform view setting (`ViewSettings`, alias `sagtaryArmorHitsView`, layer `SUB_VIEW`) whose class is a Gameface
  window (`WindowImpl`); it is added to `IGuiLoader.entitiesFactory` when the lobby app initializes;
- the window's content is a Gameface view (`ViewComponent`) with the layout `R.mods.sagtary_armor_hits.views.HitsView`;
  the page is transparent, so the 3D hangar shows through it;
- a lobby state (`SFViewLobbyState`, child of `SubScopeSubLayerState`) is added to the lobby state machine
  (`AppLifeCycleEvent.INITIALIZING`, `addStateConfigurator`); entering it fires a `LOAD_VIEW` event for the alias, and
  the mod loads the view (`app.loadView`), as the client's package business handlers do;
- the lobby draws its header and footer as opaque bars ("old style", CSS class `base__oldStyle` with a background
  pattern) around a sub view in a frame, and the window then gets only the space between them; the Flash lobby page
  (`LobbyPageSubContainer.onViewVisibilityChanged`) leaves a view out of the frame when its wrapper reports
  `isFullScreenModeSupported`, which a Gameface page sets with `viewEnv.setFullscreenModeSupported(true)`;
  `HitsView.js` does that, like the armor page, and puts `viewEnv.getExternalPaddingsRem()` (the space of the header
  and the footer, updated on `self.onPaddingsUpdated`) into the CSS variables `--external-padding-*`;
- the page draws the armor page's shading itself (`Page_base__armor` in `vehicle_hub/main/main.css`) over the whole
  screen, so the dark fade under the footer comes from the page, not from the footer;
- the state has no `LobbyStateFlags.HANGAR` flag: the lobby header picks its type by that flag, and without it shows the
  page header (hangar button, page title, wallet) instead of the full hangar header; the hangar button closes the
  screen;
- the 3D scene is set like on the armor page (the client's `VehicleHubState` and `ArmorState`): entering the state
  moves the hangar vehicle to the customization place (`HangarCustomizationEvent.CHANGE_VEHICLE_MODEL_TRANSFORM`, the
  place and angles of `customizationHangarCFG()`), and leaving it puts the vehicle back
  (`RESET_VEHICLE_MODEL_TRANSFORM`, `turretAndGunAngles.reset()`);
- leaving the state first stops the view's presenters (`hits_view.SCREEN_LEFT_EVENT` on the event bus), then puts the
  vehicle back: the view closes about 0.5 s later, and its hit lines, which follow the vehicle on every frame, would
  see the vehicle on its way back and fly the garage camera after the hit (the shooter view);
- the state is a `SubhangarStateGroupConfigProvider` (`hangar_camera.armorCameraConfig`): the client's
  `SubhangarObserver` activates the subhangar groups
  `VehicleHub` and `VehicleHubArmor{Small,Medium,Large}Tank` (by the vehicle size, `selectItemByTankSize`), which
  switches to the armor camera (`Armor_Inspector_Camera`); the camera moves there at once (`CameraMover`), as a smooth
  move would fly it from the hangar up to the customization place; the group is chosen for the vehicle in the hangar
  when the screen opens and stays when the vehicle changes;
- the hangar shows the vehicle the hits panel shows the hits on, as the preview vehicle like on the Vehicle Hub
  (`g_currentPreviewVehicle.selectVehicle`): the target of the chosen hit, without one on the received side the vehicle
  the player entered the battle with (the copied vehicle for a maps training dummy), no vehicle when there is none
  to show: no battles, no hits on the dealt side (`HangarSpace.removeVehicle`). The vehicle has the modules it had in the battle (the compact
  descriptor kept in the battle's vehicle catalog), as the hit points are on them; a battle recorded
  without it shows the default modules. Closing the screen shows the current vehicle again (`selectNoVehicle`);
- the chosen hit is drawn in the 3D scene over that vehicle (`hit_lines.py`). The hit points are in the space of
  their parts (`DamageFromShotDecoder.parseHitPoint`: the part and the shell's way through it); a point is the middle
  of that way and the shell's direction is along it, like the Battle Hits mod does, put into the scene by the part's
  node (the node the client puts the hit effects on). Before that the hangar vehicle turns its turret and gun as the
  hit's vehicle had them (`Hit.targetPose`), like the client's armor screen turns them; without a chosen hit the
  vehicle goes back to the hangar's pose. The nodes take a new pose when a next frame is drawn, sometimes after the
  lines are first put, so the lines are put again before every frame by the nodes as they are then
  (`SceneLines.follow`) and follow the turret and the gun; when the chosen hit's first point moves so, the shot panel
  and the shooter view get it again. The vehicle's collision model is used only for the armor's normal at a last
  ricochet (once, kept in the part's space): it comes a few frames after the vehicle and answers with wrong points
  before that.
  When: at once if the hangar already shows the hit's vehicle, loaded; else on `HangarSpace.onVehicleChanged` after
  the hangar vehicle presenter asked for it (the parts are in their places then); the lines go on
  `onVehicleChangeStarted` and on another hit. All in white (`hit_way.py`): a solid line to the first point, dashes
  with gaps after a ricochet or spaced armor, at the line's start a dot and rings as a cone back towards the shooter;
  the other hits' ways ("All" lines) thinner, without the dot and the rings; a line is a cylinder 18 mm thick (12 mm for the others)
  drawn with the client's debug drawer (`DebugDrawer.DebugDrawer().cylinder()`, tested against the scene's depth, so the vehicle
  hides what is behind it), again on every frame. The debug drawer draws after the client's armor overlay, which
  covers every scene model whatever its shader (`glow.fx`, `glow_noalpha.fx`, opaque `lightonly.fx` were tried). The way:
  2.5 m before the first point; on to the next point after a ricochet or spaced armor; 1.5 m out of a last ricochet
  in the mirrored direction; none after a penetration; only the first point for a high explosive shell (its other
  points are what the burst hit). A splash has no points: the hit keeps where the shell burst
  (`showDamageFromExplosion`'s center, in the hit vehicle's chassis space), drawn as a sphere of three rings around
  the chassis' axes with a dot on the burst, and a dashed line down (or up) to the tracks' level (the chassis space's
  ground): the shell may burst above or below the tracks (a slope, a hole, a rock, a wall), while the
  hangar's floor is flat. The explosion radius (about 10 m for a big gun) is
  not drawn: it covers the hangar. Tried before: a Gameface overlay projected every frame (thin and colored, but flat,
  over the vehicle), the client's cube `objects/misc/bbox/unit_cube_1m_proxy.model` (lit, of one bluish color) and
  the mod's own tube models with the glow shader (under the armor overlay);
- the page passes the mouse over the scene to the hangar camera like the client's `SceneWrapper`: a layer under the
  panels sends drags (`dx`, `dy` in pixels) and wheel steps (`dz` of 600) to `onMoveSpace`, and the hangar camera
  (`HangarCamera`) fires `CameraRelatedEvents.LOBBY_VIEW_MOUSE_MOVE`; for `onMouseOver3dScene` it fires
  `NOTIFY_CURSOR_OVER_3DSCENE`; the
  panels' container lets the mouse through (`pointer-events: none`), the panels do not.

The page is in `gui/gameface/mods/sagtary_armor_hits/HitsView/`: `HitsView.html`, `HitsView.css`, `HitsView.js`, and its parts split off into components, the hits panel (`HitsPanel`), the scene panel (`ScenePanel`), the settings button with its menu and the file buttons (`SettingsButton`) the bug button (`BugButton`) and the minimap (`Minimap`), and the pieces they reuse, like React components: the drop-down menu (`DropMenu`: a click elsewhere or Escape closes it) and its check box (`CheckBox`), the settings menu's and the hits filter's; the scroll view of the lists (`ScrollView`), the battle selector's and the hits list's; the hit icons (`HitIcon`) and the shell plates (`ShellPlate`), the hits list's and the shot panel's. A component is a folder `components/<Name>/` with its script and its styles: a part's script is an ES module that makes the part's nodes with `createElement` (`mount<Name>`, once, before the first drawing, so they are there at once) and draws them from the model (`draw<Name>`, on every change); a reusable piece's gives a function that makes it (`checkBox`, `dropMenu`, `hitIcon`, `shellPlate`) or a class (`ScrollView`); its user imports it, `HitsView.html` links its styles. The helpers the scripts share are in `common/`: nodes (`dom.js`), the model's arrays (`model.js`), the client's tooltips (`tooltip.js`). Tried: a component's markup in an HTML file of its own, loaded with an `XMLHttpRequest`, comes after the scripts have run, so the page would have to wait for it.

The battle selector shows the selected battle (map preview `gui/maps/icons/map/small/<map>.png`, map, result,
vehicle, time) and opens the list of the session's battles grouped by date. Every text of it is the client's: names by
the ids, the result from the client's `#event_boards:summary/result/*` texts, the date and the time in the client format; it is styled like the client's dropdowns (the armor page's overlay type: the client's arrow and list item
background). The battles are kept in memory only, so the list starts empty with every game start; without battles the card says so. To add a field:
a field in `Battle.FIELDS` and in `battleFromAvatar`, a property in `BattleItemModel`, a line in `_fillItem`, and its
place on the page.

The hits panel under the selector shows the hits of the selected battle, on the player's vehicle and by the player, in one list in the battle's order. Its header: the filter, which says what the list shows (all hits or the chosen side's mark and name, then the chosen results' icons only) and opens its menu, a drop-down menu like the settings', with the same check boxes: the sides ('All', on me, by me), a line, the results ('All' and each result), each with how many hits it has under the other group's choice. 'All' stands alone: while it is on the others are empty, a click on another line chooses only that one, the next ones add or take away; when all of a group or none are left, 'All' is on again. The filter is kept for the session (the screen opened again, another battle). At the header's right, after a line, the chosen hit's place among the shown ones and the arrows that step through them, up and down the list; the header's buttons are text and icons only, without frames. The results' names are the client's texts (`#battle_results:common/tooltip/damage/header`, `#ingame_gui:hitMarker/blocked`, `#ingame_gui:hitMarker/ricochet`, `#armor_inspector:armorValues/title/no_damage`), the filter's icon is the client's carousel filter (`gui/maps/icons/hangar/filter/filter_button.png`), the filter's damage icon the red one for both sides. A row of the list has no number: its side is a bar at its left and a faint gradient from it (red on the player, green by the player, as on the minimap); its frame is inside its height, light on hover, the accent's on the chosen hit, whose time is in the accent too. Then the time and the order of the client's damage log:
damage (none when the hit took none),
result, the critical icon for a hit with crits (no count), shell kind (white plate, gold for a premium shell; an SPG's inverted like in the client's damage log: dark, its frame and text white or gold), vehicle class, vehicle; the player last). The list is laid out in columns, each as wide as its widest cell, so a longer text (a shell kind in another language) widens its whole column: Gameface has no grid or tables, so the columns are flex columns of cells over a layer of row backgrounds that takes the hover and the clicks. Its result icons are the mod's copies in
`gui/maps/sagtary_armor_hits/hits/`: the client's damage log icons (damage, critical, blocked) cut out of its battle
atlas, and the mod's own ricochet (a dashed way off a plate, on a pink square) and no damage (the blocked shield in
cyan, a dash inside), drawn in their style in the colors of the armor tooltip's results' texts. Its vehicle class icons are the client's damage log icons, taken from the
client's battle atlas (`gui/flash/atlases/commonBattleLobby.dds`, positions from its `.xml`) as CSS sprites; the
shell kinds are the client's damage log texts (`#ingame_gui:damageLog/shellType/*`).

The minimap at the bottom of the hits panel shows the selected battle's map: the client's map seen from above, `gui/maps/icons/map/<map>.png` (300 x 300, the image of its maps training page, by the map folder name), which the client has for the maps of the random battles but not for some event and mode maps (the minimap is hidden then). The panel goes down to the bottom of the left column. The hits list and the minimap share the height under the panel's nav equally (the same flex): the minimap up to its header and a square map as wide as the panel, the list the rest, so on a high screen the map is in the corner under a long list. With little height both get lower, the list down to 4 rows, the map with no limit, square and in the middle. Gameface has no `margin-top: auto` in a flex column: it does not push the minimap down. Gameface counts an item's `min-height` as used height but grows the item from its `flex-basis`: with `flex-basis: 0` under a `min-height` the panel has that much empty at its bottom, so the list and the minimap both start from the list's minimum. Its header folds the map away and back, for this opening of the screen only; folded, the list takes the height. The map is a square, its side set by the script to the smaller size of the room under the header (a `ResizeObserver`), with the image over all of it; the vehicles of the chosen hit's snapshot are marks on it, placed in percents of its side: their icons cut out of the battle atlas's texture (its own size behind a box of the icon's size, moved to the icon), the icon's anchor on the vehicle's place, scaled and turned about it. The icons' size follows the side as on the battle's minimap (`MinimapSizeConst`): its entries scale with the map from its own size (1000 pixels, worked out from a screenshot), the vehicles' icons back by `ENTRY_SCALES` at its sizes (210 to 610 pixels, in a straight line between them, not below the smallest), the player's arrow not; all of them 1.5 times larger (`ICON_FACTOR`), the mod's own. A vehicle without an icon is a square mark, white the player's, green the allies', red the enemies' (the client's `whiteColor`, `greenColor`, `redColor` of `gui_colors.xml`). Under all the icons, drawn before them (first all the corners, then all the icons, both in the same order), the heading of each turret the client saw: the mod's own corner in `gui/maps/sagtary_armor_hits/minimap/` (`turret_player.png` white, `turret_ally.png` green, `turret_enemy.png` red, the same colours), two lines 44° apart, 34 pixels long, 0.9 at the icon's edge fading to nothing at their ends, between them a fill of 0.35 fading out by 20 pixels, drawn at twice its size; its apex on the vehicle, turned to the turret's heading, scaled as a vehicle's icon is.

The file buttons are in the settings menu under the settings, in every build: a floppy disk writes the chosen
battle to `mods/sagtary_armor_hits/hits/hits_<battleId>.json` (`BATTLE_FILES_DIR`; off without a battle), over the
file of the same battle saved before; an arrow up reads the battles of all the `hits_*.json` files of that folder.
A player sends the battle's file with a report, the developer puts it into the folder and looks at the battle without
playing it; the system message tells the full path. A `.env` file is not used: Python 2.7 of the client has no reader of it
(python-dotenv is a third-party package), and the mod runs in the game folder, not in this repository.

The armor overlay of the client's armor screen is a CGF component (`ArmorInspectorComponent`) put on the hangar
vehicle, so the hits screen can show it without the Vehicle Hub. The overlay panel presenter puts it on the vehicle's
game object on `HangarSpace.onVehicleChanged` and takes it off on `onVehicleChangeStarted`, on "no overlay" and when
the screen closes. For the penetration chance it sets the chosen hit's shell as the armor page sets its attacker's
(`setShellParamsFromVehicle`): the shot of the shooter's gun with the hit's shell kind, premium or not (the hit's
shooter in the battle's vehicle catalog, with its modules from the compact descriptor).

The armor tooltip is the client's `ArmorTooltipWindow`, made, filled and loaded as the armor page does. Its page
tells the client its size only from its first drawing (a `ResizeObserver` set up once) and draws nothing without armor
layers, so the window must be filled with armor before `load()`: a window loaded empty, or filled when it has loaded,
is laid out only after the client's 3 s "Size calculation timeout". The presenter makes a window only where the mouse
ray meets armor (a collision with a material), fills it, then loads it.

## Logging

All modules log to the `sagtary.armor_hits` logger. The lines go to `game.log` in the game folder. The mod logs one
line when it starts, `[INFO] [Main] [SCRIPT] [sagtary.armor_hits] init v1.4.0` (`, debug on` with the `debug`
setting), and then only what fails: warnings and errors with their tracebacks. The `debug` setting turns on the debug
record only (`data/debug_recorder.py`): raw server calls in files, nothing more in the log.

A handler of a client event that passes an error on (`Event.Event`: the hangar space's, the camera manager's, the service channel's, a window's) catches and logs its failures: an error out of it goes into the client's code, and the event's other listeners miss the call. The events of `g_playerEvents` and of the arena (`SafeEvent`) and of `g_eventBus` log an error themselves and go on.

## Version 2

`mod_sagtary_armor_hits_v2.py` and the package `sagtary_armor_hits_v2` are a mod of their own in the same `.wotmod`: own hooks, settings, logs and folders. Version 1 and version 2 never import each other and share only images. Version 2 collects the data of a battle; its page in the hangar shows the battle selector and the hits of the selected battle, with a filter, the chosen hit's vehicle in the hangar, the minimap and the details of the hit, so far. The design and its reasons: [v2-refactor-plan.md](../v2-refactor-plan.md).

| Part | Does |
| --- | --- |
| `app.py` | makes the objects and wires them; `App.start()`, `App.stop()` |
| `config.py` | folders, limits, default settings |
| `game/` | the only part that knows the client: hooks and subscriptions (`listeners.py`, `hooks.py`), the client's data to events (`mapper.py`), groups of battle modes, the error boundary |
| `services/` | a handler for each event, `EventBus`, the interfaces of the storages |
| `models/` | `Battle` with its rules and the events, plain Python |
| `storage/` | battles in memory, battle files, the settings file, the trace files |
| `queries/` | the data the page shows, made from the battles, plain Python: the list of battles; which records belong to which hit (`hit_matching.py`, rules in [v2-hit-matching.md](v2-hit-matching.md)); the rows of the hits list and its filter; the minimap's vehicles, their places and layers (`minimap.py`); the players, the distance and the damaged modules and crew of a hit (`hit_details.py`, `device_damage.py`) |
| `ui/` | the page in the hangar (`hits_page/`: the page and a module for each component, its view models and presenter), the 3D hangar behind it (`hangar/`: its vehicle and camera) and the button that opens it (`lobby_button.py`, `footer_button.py`), with the client's Gameface API; the client's names and pictures of maps and vehicles (`client_names.py`); the client's battle atlas, the minimap's icons (`battle_atlas.py`); the client's vehicles and shells for `queries/` (`vehicle_items.py`); the optional mods it needs |

A call of the client goes one way: `GameListeners`, `mapper`, an event, `EventBus`, its handler, `Battle`. Three things are only in the trace, not in the battle: a hit between other players (neither the target nor the attacker is the player), a hit on a vehicle already destroyed (the player's shot result on one too), and the data (battle events, hit directions, ammo, damage infos) of the ally the player watches after the own death. `tests/architecture` checks which part imports which.

Files, relative to the game folder:

- `mods/sagtary_armor_hits_v2/settings.json`: `debug` (the trace), `show_button_in_mods_menu`, `show_battle_timer_time` (the time of a hit in the list is the time left, as on the battle timer, not the time since the battle began), `show_friendly_fire` (the hits list shows the hits on allies without damage), `battle_modes` (`off`, `session` or `file` for each of `random`, `competitive`, `training`, `fun`, `other`) and `armor_overlay` (`no_armor`, `nominal` or `penetration`: the overlay type chosen on the page, not in the settings menu). Read at the start and at the start of each battle; the page writes it on every change in the settings menu and on every overlay type chosen. No file: `debug` off, the button in the mods menu, the time since the battle began, no friendly fire, all groups `session`, the penetration chance. A broken file or a wrong value: an error in `game.log`, the settings in memory stay (at the start the defaults).
- `mods/sagtary_armor_hits_v2/battles/`: a file for each battle of a group with `file` and each battle saved from the settings menu. At the start the mod reads the 50 files saved last (`BATTLES_IN_MEMORY`) into memory; the button at the end of the battle list raises the most battles in memory by 25 (`MORE_BATTLES`) until the game closes and reads the 25 newest files that are not in memory; a broken file or one of another format is passed over with an error in `game.log`, the next one is read in its place. The settings menu's delete removes all the battles: in memory and all `battle_*.json` files of the folder (`services/saved_battles.BattleFiles`); a file that cannot be deleted does not stop the others, then there is no message.
- A battle of another version of the game can name a map or a vehicle this client does not have. Without the map its picture in the battle list is a black box without a name and the minimap is hidden; a vehicle the client cannot make is one not known, with all the vehicles of its player (`queries/known_vehicles.py`).
- `logs/sagtary_armor_hits_v2/`: the trace with `debug`, JSON Lines, a file for the start of the game and for each battle, the last 20.

`game.log` gets only version 2's errors, each time one happens. Everything else is in the trace.

The page is built like the client's vehicle armor page, as version 1's hits screen, with version 2's own code and resources: a Gameface window in the sub view layer (`HitsPageWindow`, alias `sagtaryArmorHitsV2Page`), a lobby state (`HitsPageState`) whose page header has the hangar button (Escape on the page without an open menu goes back too, `goBack`), and a transparent full screen page `R.mods.sagtary_armor_hits_v2.views.HitsPage` (`gui/gameface/mods/sagtary_armor_hits_v2/HitsPage/`). The button that opens it:

| Installed | Button |
| --- | --- |
| ModsList API, `show_button_in_mods_menu` on | entry in the ModsList API mods list |
| OpenWG Gameface; ModsList API with `show_button_in_mods_menu` off | button in the hangar footer, `R.mods.sagtary_armor_hits_v2.views.FooterButton` |
| neither | no button; the trace's `app_started` tells it |

Whether an optional mod is installed is told by its file in the game's resources (`ResMgr.isFile`), not by an `ImportError`.

The page is made of components, like React ones. A component is a module in `ui/hits_page/` (its view models and its presenter, which fills its part of `HitsPageModel` from `queries/`) and a folder in `HitsPage/components/` of the Gameface page (its script and style: `mountX(parent)` makes its nodes once and gives the model paths it reads and its drawing). `HitsPage.js` mounts the components into the page's places: the left column (the battle selector, the hits panel with the minimap at its bottom), the right column (the hit details), the settings button (its menu from top to bottom: the title, the settings on or off, how the battles of each group of modes are kept, chosen in a list under the group's row, the save of the selected battle and the delete of all the battles, which asks first in its place, and the mod page's link, opened in the system browser; the results of the save and the delete are the client's messages, `SystemMessages`), the scene bar at the bottom in the middle of the screen (the overlay select, then the scene's other components left to right on one plate); `common/model.js` draws a component again when one of its paths changes. Shared pieces (`ScrollView`, `DropMenu`, `CheckBox`, `ToggleGroup`, `HitIcon`, `ShellPlate`) are components too; `common/` has only helpers without markup. Escape is listened to in one place (`common/escape.js`): it closes the open menus (each drop-down menu and the battle selector's list tell it whether they are open), and only when none is open the page (`onClose`).

The minimap (`ui/hits_page/minimap.py`, `components/Minimap/`) shows the vehicles of the snapshot taken at the chosen hit, not when its shell was fired: the battle keeps nothing of that moment. It looks and folds as version 1's, which has no names, no zoom and no health. The buttons in its header (`ToggleGroup`) make the map 2 or 4 times larger than its view; another zoom and another hit put the recorder in the view's middle, or as near to it as the map's edges let it (the view's middle stays when the map does not have the recorder), and the mouse drags the map, not past its edges; the icons, the names and the line keep their size. The zoom stays from hit to hit while the page is open. The page tells another hit by the model's `hitKey`: the same hit is drawn again too (the view's size), and then the map stays where the mouse put it. The layers from the top: the recorder, the other player of the hit, the squadmen, the enemies, the allies, both by class: light tanks, tank destroyers, medium tanks, SPGs, heavy tanks; a vehicle of an unknown class is a plain square under all. The corners of the guns' headings (`rotation_y + turret_rotation_y`) are in the same order, all of them under all the names, the names under all the icons. Each vehicle but the recorder's has its short name next to the icon, in the color of the side's health ring with a soft dark shadow (`text-shadow`) and no plate, as on the battle's minimap, at the right, or at the left where the map ends; a vehicle the client did not see (`is_visible` 0) has no corner. Round each icon, the recorder's arrow too, is a ring of its health, the recorder's white, in the icons' layer, from the top clockwise: `health` of the snapshot without the damage of the hit and of those before it at the same moment, by `max_health` of the player's last vehicle known by then; with 0 (the hit destroyed it) the dark track with its shadow stays alone, and no ring at all when the health is not known (the model's `hasHealth`). Of a vehicle too far for the client to have an entity (`is_visible` 0) it is the last health the client knew, `BattleFieldCtrl.getVehicleHealthInfo`, the full one of a vehicle not seen yet; the battles saved before 2026-12-23 have none, so no ring. It does not change until the vehicle is seen again: then it was right for 299 of 326 enemies and 77 of 100 allies seen before, and for 115 of 130 enemies not seen before (10 battles of 2026-12-23). The snapshot's health is before the damage of its moment: the client gets the new health after the hits (96 saved battles, 7394 hits: never less than that damage). It is two pictures without the side's color: the dark disc with the track and its shadow (`minimap/health_back.png`) as it is, and over it the white ring (`minimap/health_ring.png`) as a mask of the color of the side. The marks of a vehicle are put on its place in whole pixels, as the page rounds each node on its own and the icon would come off the ring's middle; the drawings of the atlas's icons are 0.5 pixel left of their cells' middle, which the anchor takes in. The shot's line, over the corners and under the names, goes straight from the attacker's place to the target's at the hit, green by the recorder, red on the recorder: the battle keeps no tracers, so it is not the shell's real way. When the client did not know where the attacker was, it is a ray that fades out from the target to the edge of the map, against the shell's heading of the hit indicator (`hit_directions[].hit_dir_yaw`, the way the shell flies in the world). Destroyed vehicles are left out but the two of the hit. Squadmen have the client's gold icons and a gold corner. The corners are white pictures as masks over the color of the side: `gun_corner.png` for a vehicle with a health's ring, drawn from the ring's edge on, as the ring covers the middle; `turret_player.png`, from the vehicle's place on, for one without a ring. The colored ones are version 1's only.

The hit details (`ui/hits_page/hit_details.py`, `components/HitDetails/`) show the chosen hit in the right column: the cards of the attacker and the target (`vehicle_card.py`, `components/VehicleCard/`), then the sections of its numbers: the damage, with the icon of a kill when the hit destroyed its target, and the shell's average; the penetration at the distance of the hit with the shell's plate, the average, what the distance took off it, the chance; the armor, its layers and what the angle added; the hit's and the ricochet angle and the shell's caliber; the distance; the number of the critical damages, for a hit on the recorder with the modules and the crew under it (`damaged_devices.py`, `components/DamagedDevices/`) in the state this hit left them in, for a hit by the recorder with rows of what is known of them. The names are the client's texts (`ui/client_names.py`: mostly its death camera's); only 'Shooter', 'Target', 'No ricochet', 'Track(s)', 'Wheel(s)' and 'Module or crew' are the mod's. The numbers of the shell are those of the attacker's gun with the hit's shell kind, without the shell's mode; without the attacker's vehicle or its shell there is no penetration. The distance is between the two vehicles of the hit's snapshot, along the ground when the client did not see one of them (it knows no height then). The armor, the angle and the chance are not in the battle: `ui/hangar/hit_armor.py` counts them on the hangar's vehicle with the client's armor page functions, along the shell's line at the hit's first point, once the vehicle's collision model has loaded and its turret has the hit's pose (`HangarShot`, up to 300 frames); then `HangarScene.follow_hit_armor` has the details drawn again. A value counted now, not of the battle, is underlined with dashes. The 3-caliber rule (`HitArmor.is_overmatch`), as the client's armor page counts it: an armor piercing shell does not ricochet at any angle when its caliber is over 3 times the nominal armor, for each armor on the way that it could ricochet off, up to the first one that is not spaced. HEAT shells have no such rule. Then there is no ricochet angle but a row 'No ricochet (3-Caliber Rule)' in its place, without the numbers; the rule's name is the client's. The damaged kinds are those of the crits mask of the hit's direction; which track, wheel or loader it was is told by the damage infos (`damage_infos[].extra_index`, the client's name of the extra), and only by them. Of a hit by the recorder (`queries/dealt_crits.py`) the client is told less: the flags of the shot's result (`shot_results[].hit_flags`) name a track (a wheel), a gun and a fire, the `CRIT` event has the number of the kinds of modules and crew roles, and nothing tells whether a module is critical or destroyed. One module is an exception: the health of a vehicle the recorder destroyed is a code below 0 when its ammo rack was destroyed (`vehicle_deaths[].health` from `Vehicle.onHealthChanged`, the client's `SPECIAL_VEHICLE_HEALTH`); then there is a row 'Ammo Rack Exploded!' (the client's text) with the red icon, one of the number. An ammo rack damaged in a vehicle that lives on is not told. So the rows are 'Track(s)' ('Wheel(s)' of a wheeled vehicle), as nothing tells how many, the gun, the fire (it is not of the number) and 'Module or crew' for the rest, without an icon, with their number after it from 2 on ('Module or crew × 3'). The icons are 46 x 40, as the damage panel's: the modules' are its orange ones with the glow made white (`modules/*_white.png`), as orange and red mean critical and destroyed; the fire (`modules/fire.png`) is the damage log's (`damageLog_fire_enemy_16x16`) made larger, with the sharp flame of the death camera's (`death_cam/ignition.png`). An event of two hits has the sum of both: as many crits as hits is one each, of more the number of each hit is not known. Without the number the section has a dash and the rows only what the client named, or 'Module or crew' alone when it named nothing. Over a module of a card is the client's own tooltip of it: the page asks the view for it (`common/tooltip.js`, `HitsPageView.createToolTip`, `getTooltipData`); a maps training dummy has none. An item of a list of view models must have no field named `value`: the page's `arrayItems` takes it for Gameface's wrapping of the item.

The 3D hangar stays as the main page shows it: no other place for the vehicle, no other camera. `ui/hangar/scene.py` (`HangarScene`) is the page's while its lobby state is entered: the state opens it before the view loads and closes it when it is left, as the view closes about 0.5 s later; what the view asks for while it is closed changes nothing. While it is open:

- the hangar shows the target of the chosen hit (`HitRow.target_vehicle_descriptor`), and no vehicle when the target is not known and without a chosen hit: no hits shown (no battle, none in the battle, none through the filter) (`vehicle.py`): as the client's preview vehicle (`g_currentPreviewVehicle`) with its modules of the battle and the client's empty outfit with the national emblems, without marks of excellence on the gun (the client would draw the player's own ones of the vehicle type: while a vehicle of a battle is shown, `HangarVehicleAppearance._getThisVehicleDossierInsigniaRank` gives none, and it is put back before the hangar's own vehicle loads again; a method another mod put over it meanwhile stays); a maps training dummy as the vehicle it copies, with its default modules; nothing else of the hit yet;
- the client's armor overlay on the vehicle (`armor.py`), the type chosen in the overlay select at the bottom of the page: the armor page's armor inspector component (`ArmorInspectorComponent`) on the vehicle's game object, put on when the hangar has loaded a vehicle (`onVehicleChanged`, the entity's `isVehicleLoaded`) and taken off when it starts to change it (`onVehicleChangeStarted`) and when the scene closes; another type is put on 0.1 s after the old one is taken off, as on the armor page. The penetration chance is of the chosen hit's shot, set as the armor page sets its attacker's (`setShellParamsFromVehicle`): the first shot of the attacker's gun (`HitRow.attacker_vehicle_descriptor`) with the hit's shell kind and premium or not (either when not known); without one the overlay is the nominal armor;
- the camera is free and still (`camera.py`): no collisions and pitch limits of ±1.5 rad, so it looks from under the vehicle; the client's idle flight and parallax off (`FORCE_DISABLE_IDLE_PARALAX_MOVEMENT`); set again when the client sets the camera up (`onCameraSwitched`, `onVehicleChanged`); choosing a hit does not move it. Closing the scene puts back the pitch limits, the camera into them, the collisions, the idle flight, the hangar's own vehicle;
- the page's mouse over the scene (`SceneInput`, under the other components) goes to the camera like on the client's pages (`SpaceInteractionPresenter`): drags and wheel steps to `onMoveSpace`, which fires `LOBBY_VIEW_MOUSE_MOVE`, and `onMouseOver3dScene`.

Tools, run with `.venv\Scripts\python.exe`:

- `tools/trace_report.py <trace>...`: what is in a trace.
- `tools/trace_to_recording.py <trace> <name>`: a battle's trace as a test in `tests/battles/recordings/`.
