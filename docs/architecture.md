# Architecture

## Repository

```
build.py                      build the .wotmod, optionally install it
src/gui/mods/                 Python sources, packed to res/scripts/client/gui/mods/ as .pyc
  mod_sagtary_armor_hits.py   entry point: the game imports it and calls init() / fini()
  sagtary_armor_hits/         code of the mod
resources/                    packed to res/ as they are
  gui/gen_resources/            declarations of the mod's own R.mods.sagtary_armor_hits.* resources
  gui/gameface/mods/sagtary_armor_hits/   Gameface pages, scripts and styles
    HitsPage/                   the page
      common/                   helpers its scripts share
      components/<Name>/        a part of the page or a reusable piece: its script and its styles
    FooterButton/               the button in the hangar footer
  gui/maps/sagtary_armor_hits/  images
docs/                         notes: the architecture, the battle file, the client's data, the hit matching
tests/                        tests, run by build.py
tools/                        tools for the trace files
requirements-dev.txt, setup.cfg   development tools (.venv, Python 2.7) and their settings
```

The game loads every `gui/mods/mod_*.pyc` and then calls its `init()`; `fini()` runs when the client shuts down.

Everything in `res/` is shared by the game and all mods, so this mod keeps its files in folders of its own: `gui/mods/sagtary_armor_hits/`, `gui/maps/sagtary_armor_hits/`, `gui/gameface/mods/sagtary_armor_hits/`. The declaration file is `gui/gen_resources/sagtary_armor_hits.json`: a file with the name of a client one replaces it.

## Package

| Part | Does |
| --- | --- |
| `app.py` | makes the objects and wires them; `App.start()`, `App.stop()` |
| `config.py` | folders, limits, default settings |
| `game/` | the only part that knows the client: hooks and subscriptions (`listeners.py`, `hooks.py`), the client's data to events (`mapper.py`), groups of battle modes, the error boundary |
| `services/` | a handler for each event, `EventBus`, the interfaces of the storages |
| `models/` | `Battle` with its rules and the events, plain Python; its file and fields: [battle-file.md](battle-file.md) |
| `storage/` | battles in memory, battle files, the settings file, the trace files |
| `queries/` | the data the page shows, made from the battles, plain Python: the list of battles; which records belong to which hit (`hit_matching.py`, rules in [hit-matching.md](hit-matching.md)); the rows of the hits list and its filter; the minimap's vehicles, their places and layers (`minimap.py`); the players, the distance and the damaged modules and crew of a hit (`hit_details.py`, `device_damage.py`, `dealt_crits.py`); what the 3D scene shows of a hit (`hit_scene.py`) |
| `ui/` | the page in the hangar (`hits_page/`: the page and a module for each component, its view models and presenter), the 3D hangar behind it (`hangar/`: its vehicle, camera, armor overlay and the hit's way) and the button that opens it (`lobby_button.py`, `footer_button.py`), with the client's Gameface API; the client's names and pictures of maps and vehicles (`client_names.py`); the client's battle atlas, the minimap's icons (`battle_atlas.py`); the client's vehicles and shells for `queries/` (`vehicle_items.py`); the optional mods it needs |

A call of the client goes one way: `GameListeners`, `mapper`, an event, `EventBus`, its handler, `Battle`. Three things are only in the trace, not in the battle: a hit between other players (neither the target nor the attacker is the player), a hit on a vehicle already destroyed (the player's shot result on one too), and the data (battle events, hit directions, ammo, damage infos) of the ally the player watches after the own death. What the client gives, call by call: [client-data.md](client-data.md).

`BigWorld.serverTime()` is read once for a call, so a hit and its snapshot have the same `server_time`. References to the client's entities live only inside a callback; the battle and the storages keep only JSON values. The code runs in the game's main thread, between the frames: battle files are written when the player leaves a battle, when its results come and from the settings menu, never in a battle.

A battle of a group with `off` is collected like any other and taken out of memory when the player leaves it: otherwise each of its events would be about a battle that is not there. A replay always stays in memory and is never saved by itself.

### Who imports what

Imports go inward, to `models/`. `tests/architecture/test_imports.py` has the exact table and checks it:

| Part | May import of the mod | The client's modules |
| --- | --- | --- |
| `models/` | `models` | no |
| `services/` | `models`, `services` | no |
| `storage/` | `models`, `services.interfaces`, `storage` | no |
| `queries/` | `models`, `services.interfaces`, `queries` | no |
| `game/` | `models.events`, `services.event_bus`, `game` | yes |
| `ui/` | `ui`, `queries`, `services.interfaces`, `game.error_boundary` | yes |
| `app.py` | everything | no |

So the rules, the matching and the page's data are tested without the game, and only `app.py` ties `game/` to `storage/`.

## Errors

An error out of a mod's import (other than an `ImportError`) or of `init()` would close the client. The mod starts whole or not at all: the entry module logs the error, stops the parts already started, and the client goes on without the mod. Importing a module and making the objects change nothing in the client: a part changes it in its `start()`.

Errors are caught in two places only, the entry module and `game/error_boundary.py`, which wraps each callback the mod gives to the client; `tests/architecture` checks it. An error out of a handler of an `Event.Event` (the hangar space's, a window's) would go into the client's code, and the event's other listeners would miss the call.

A hook (`game/hooks.py`) calls the client's method first, then the listener, so an error of the mod never stops the game's own work. Other mods can wrap the same method: the hook calls what lies under it, and `stop()` puts the method back only when no other mod has wrapped it since.

An error during a battle loses the event it happened in; the next ones go on. When they depend on it (no battle, as `AvatarReady` failed), each fails with a line of its own. Nothing is counted, limited or left out as a repeat.

## Files

Relative to the game folder:

- `mods/configs/sagtary_armor_hits/config.json`: `debug` (the trace), `showButtonInModsMenu`, `showBattleTimerTime` (the time of a hit in the list is the time left, as on the battle timer, not the time since the battle began), `showFriendlyFire` (the hits list shows the hits on allies without damage), `battleModes` (`off`, `session` or `file` for each of `random`, `competitive`, `training`, `fun`, `other`) and `armorOverlay` (`no_armor`, `nominal` or `penetration`: the overlay type chosen on the page, not in the settings menu). The versions before 2.0.0 have the same file without `showBattleTimerTime` and `armorOverlay`; a key that is not there has its default. Read at the start and at the start of each battle; the page writes it on every change in the settings menu and on every overlay type chosen. No file: `debug` off, the button in the mods menu, the time since the battle began, no friendly fire, all groups `session`, the penetration chance. A broken file or a wrong value: an error in `game.log`, the settings in memory stay (at the start the defaults).
- `mods/sagtary_armor_hits/battles/`: a file `battle_<arena_unique_id>.json` for each battle of a group with `file` and each battle saved from the settings menu. At the start the mod reads the 50 files saved last (`BATTLES_IN_MEMORY`) into memory; the button at the end of the battle list raises the most battles in memory by 25 (`MORE_BATTLES`) until the game closes and reads the 25 newest files that are not in memory; a broken file or one of another format is passed over with an error in `game.log`, the next one is read in its place. The settings menu's delete removes all the battles: in memory and all `battle_*.json` files of the folder (`services/saved_battles.BattleFiles`); a file that cannot be deleted does not stop the others, then there is no message. The battles of the versions before 2.0.0 (`mods/sagtary_armor_hits/hits/hits_*.json`, formats 1 to 4) are not read and not deleted.
- `logs/sagtary_armor_hits/`: the trace with `debug`, JSON Lines, a file for the start of the game and for each battle, the last 20. See "Trace".

A battle of another version of the game can name a map or a vehicle this client does not have. Without the map its picture in the battle list is a black box without a name and the minimap is hidden; a vehicle the client cannot make is one not known, with all the vehicles of its player (`queries/known_vehicles.py`).

`game.log` gets only the mod's errors, each time one happens. Everything else is in the trace.

## Trace

A file is `trace_<date>_<time>_<number>_<start|battle>[_<arena_unique_id>].jsonl`. A battle's file goes on until the next battle, as the battle's results come in the hangar. A line is one JSON object, written at once, so the line before an error is on the disk:

```json
{"time": 12.3456, "server_time": 734.21, "level": "DEBUG", "kind": "event", "name": "ShotDamageShown", "data": {}}
```

- `time`: seconds since the file was opened, by the computer's clock; `server_time`: `null` out of a battle.
- `kind`: `game`, a call of the client with its raw arguments; `event`, the mod's event made of it (`models/events.py`), which can be read back (`from_dict`); `decision`, what the mod did (`trace_started`, the first line, with the versions and the settings, `battles_loaded`, `app_started`, `app_stopped`, `battle_started`, `battle_saved`, `results_without_battle`).

The trace has everything the battle is made of, so a battle can be made again from its trace. It is written through `logging`, by loggers under `<package>.trace` that do not propagate to the client's log. `app.py` sets up only the mod's own loggers and not with `logging.config.dictConfig`: in Python 2.7 that clears the handlers of the whole process and turns off the loggers made before it, the client's and the other mods' ones. Without `debug` the data of a line is not even made.

## Button

| Installed | Button |
| --- | --- |
| ModsList API, `showButtonInModsMenu` on | entry in the ModsList API mods list |
| OpenWG Gameface; ModsList API with `showButtonInModsMenu` off | button in the hangar footer, `R.mods.sagtary_armor_hits.views.FooterButton` |
| neither | no button; the trace's `app_started` tells it |

ModsList API needs OpenWG Gameface itself, so there is no case with ModsList API alone. Whether an optional mod is installed is told by its file in the game's resources (`ResMgr.isFile`), not by an `ImportError`.

The footer button uses the client's own API where there is one:

- Since client 2.4.1 the client reads `gui/gen_resources/*.json` of all packages into the `R` tree, so the layout is `R.mods.sagtary_armor_hits.views.FooterButton`.
- The view is a `ViewComponent`, added as a child view of the footer in `LobbyFooter._initChildren` (and of the footers of the modes: Comp7, Comp7 Light, Last Stand, Battle Royale). A footer that does not load or has no `_initChildren` in the client is skipped, with its error in `game.log`: the mod starts, and the other footers have the button.

The client has no API to put an element into the footer page: the footer script draws only its own children, by name. So `FooterButton.js` is loaded into the footer page by OpenWG Gameface (`gf_mod_inject`: it replaces the client's `gui/gameface/js/index.js`, which every Gameface page loads). The script puts the button before the menu button and calls the view model's `onClick` command. ModsList API and Aslain's Mod Menu add their buttons the same way.

## Page

The page is built like the client's vehicle armor page (Vehicle Hub, `VehicleHubWindow`):

- a Scaleform view setting (`ViewSettings`, alias `sagtaryArmorHitsPage`, layer `SUB_VIEW`) whose class is a Gameface window (`HitsPageWindow`), added to `IGuiLoader.entitiesFactory`;
- the window's content is a Gameface view (`ViewComponent`) with the layout `R.mods.sagtary_armor_hits.views.HitsPage`; the page is transparent, so the 3D hangar shows through it;
- a lobby state (`HitsPageState`, an `SFViewLobbyState`, child of `SubScopeSubLayerState`); entering it loads the view. Its page header has the hangar button; Escape on the page without an open menu goes back too (`goBack`). The state has no `LobbyStateFlags.HANGAR` flag: with it the lobby would show the full hangar header;
- the lobby draws its header and footer as opaque bars around a sub view in a frame, and the window then gets only the space between them. The Flash lobby page (`LobbyPageSubContainer.onViewVisibilityChanged`) leaves a view out of the frame when its wrapper reports `isFullScreenModeSupported`, which a Gameface page sets with `viewEnv.setFullscreenModeSupported(true)`; the space of the header and the footer comes from `viewEnv.getExternalPaddingsRem()`.

The page is made of components, like React ones. A component is a module in `ui/hits_page/` (its view models and its presenter, which fills its part of `HitsPageModel` from `queries/`) and a folder in `HitsPage/components/` of the Gameface page (its script and style: `mountX(parent)` makes its nodes once and gives the model paths it reads and its drawing). `HitsPage.js` mounts the components into the page's places: the left column (the battle selector, the hits panel with the minimap at its bottom), the right column (the hit details), the settings button (its menu from top to bottom: the title, the settings on or off, how the battles of each group of modes are kept, chosen in a list under the group's row, the save of the selected battle and the delete of all the battles, which asks first in its place, and the mod page's link, opened in the system browser; the results of the save and the delete are the client's messages, `SystemMessages`), the scene bar at the bottom in the middle of the screen (the overlay select, then the scene's other components left to right on one plate); `common/model.js` draws a component again when one of its paths changes. Shared pieces (`ScrollView`, `DropMenu`, `CheckBox`, `ToggleGroup`, `HitIcon`, `ShellPlate`) are components too; `common/` has only helpers without markup. Escape is listened to in one place (`common/escape.js`): it closes the open menus (each drop-down menu and the battle selector's list tell it whether they are open), and only when none is open the page (`onClose`).

Gameface has no grid or tables: the hits list's columns are flex columns of cells, each as wide as its widest cell, over a layer of row backgrounds that takes the hover and the clicks. It has no `margin-top: auto` in a flex column either, and it counts an item's `min-height` as used height but grows the item from its `flex-basis`.

The minimap (`ui/hits_page/minimap.py`, `components/Minimap/`) shows the vehicles of the snapshot taken at the chosen hit, not when its shell was fired: the battle keeps nothing of that moment. Its picture is the client's map seen from above (`gui/maps/icons/map/<map>.png`, or the gameplay's own one in `map/<gameplay>/`); without such a picture the minimap is hidden. The vehicles are placed by the map's bounding box (`ArenaType.g_cache[arenaTypeId].boundingBox`: x right, z up), their icons are cut out of the client's battle atlas (`gui/flash/atlases/battleAtlas.xml`, `battleAtlas.dds`). Its header folds the map away and back. The buttons in its header (`ToggleGroup`) make the map 2 or 4 times larger than its view; another zoom and another hit put the recorder in the view's middle, or as near to it as the map's edges let it (the view's middle stays when the map does not have the recorder), and the mouse drags the map, not past its edges; the icons, the names and the line keep their size. The zoom stays from hit to hit while the page is open. The page tells another hit by the model's `hitKey`: the same hit is drawn again too (the view's size), and then the map stays where the mouse put it. The layers from the top: the recorder, the other player of the hit, the squadmen, the enemies, the allies, both by class: light tanks, tank destroyers, medium tanks, SPGs, heavy tanks; a vehicle of an unknown class is a plain square under all. The corners of the guns' headings (`rotation_y + turret_rotation_y`) are in the same order, all of them under all the names, the names under all the icons. Each vehicle but the recorder's has its short name next to the icon, in the color of the side's health ring with a soft dark shadow (`text-shadow`) and no plate, as on the battle's minimap, at the right, or at the left where the map ends; a vehicle the client did not see (`is_visible` 0) has no corner. Round each icon, the recorder's arrow too, is a ring of its health, the recorder's white, in the icons' layer, from the top clockwise: `health` of the snapshot without the damage of the hit and of those before it at the same moment, by `max_health` of the player's last vehicle known by then; with 0 (the hit destroyed it) the dark track with its shadow stays alone, and no ring at all when the health is not known (the model's `hasHealth`). Of a vehicle too far for the client to have an entity (`is_visible` 0) it is the last health the client knew, `BattleFieldCtrl.getVehicleHealthInfo`, the full one of a vehicle not seen yet; the battles saved before 2026-12-23 have none, so no ring. It does not change until the vehicle is seen again: then it was right for 299 of 326 enemies and 77 of 100 allies seen before, and for 115 of 130 enemies not seen before (10 battles of 2026-12-23). The snapshot's health is before the damage of its moment: the client gets the new health after the hits (96 saved battles, 7394 hits: never less than that damage). It is two pictures without the side's color: the dark disc with the track and its shadow (`minimap/health_back.png`) as it is, and over it the white ring (`minimap/health_ring.png`) as a mask of the color of the side. The marks of a vehicle are put on its place in whole pixels, as the page rounds each node on its own and the icon would come off the ring's middle; the drawings of the atlas's icons are 0.5 pixel left of their cells' middle, which the anchor takes in. The shot's line, over the corners and under the names, goes straight from the attacker's place to the target's at the hit, green by the recorder, red on the recorder: the battle keeps no tracers, so it is not the shell's real way. When the client did not know where the attacker was, it is a ray that fades out from the target to the edge of the map, against the shell's heading of the hit indicator (`hit_directions[].hit_dir_yaw`, the way the shell flies in the world). Destroyed vehicles are left out but the two of the hit. Squadmen have the client's gold icons and a gold corner. The corners are white pictures as masks over the color of the side: `gun_corner.png` for a vehicle with a health's ring, drawn from the ring's edge on, as the ring covers the middle; `turret_player.png`, from the vehicle's place on, for one without a ring.

The hit details (`ui/hits_page/hit_details.py`, `components/HitDetails/`) show the chosen hit in the right column: the cards of the attacker and the target (`vehicle_card.py`, `components/VehicleCard/`), then the sections of its numbers: the damage, with the icon of a kill when the hit destroyed its target, and the shell's average; the penetration at the distance of the hit with the shell's plate, the average, what the distance took off it, the chance; the armor, its layers and what the angle added; the hit's and the ricochet angle and the shell's caliber; the distance; the number of the critical damages, for a hit on the recorder with the modules and the crew under it (`damaged_devices.py`, `components/DamagedDevices/`) in the state this hit left them in, for a hit by the recorder with rows of what is known of them. The names are the client's texts (`ui/client_names.py`: mostly its death camera's); only 'Shooter', 'Target', 'No ricochet', 'Track(s)', 'Wheel(s)' and 'Module or crew' are the mod's. The numbers of the shell are those of the attacker's gun with the hit's shell kind, without the shell's mode; without the attacker's vehicle or its shell there is no penetration. The distance is between the two vehicles of the hit's snapshot, along the ground when the client did not see one of them (it knows no height then). The armor, the angle and the chance are not in the battle: `ui/hangar/hit_armor.py` counts them on the hangar's vehicle with the client's armor page functions, along the shell's line at the hit's first point, once the vehicle's collision model has loaded and its turret has the hit's pose (`HangarShot`, up to 300 frames); then `HangarScene.follow_hit_armor` has the details drawn again. The 3-caliber rule (`HitArmor.is_overmatch`), as the client's armor page counts it: an armor piercing shell does not ricochet at any angle when its caliber is over 3 times the nominal armor, for each armor on the way that it could ricochet off, up to the first one that is not spaced. HEAT shells have no such rule. Then there is no ricochet angle but a row 'No ricochet (3-Caliber Rule)' in its place, without the numbers; the rule's name is the client's. The damaged kinds are those of the crits mask of the hit's direction; which track, wheel or loader it was is told by the damage infos (`damage_infos[].extra_index`, the client's name of the extra), and only by them. Of a hit by the recorder (`queries/dealt_crits.py`) the client is told less: the flags of the shot's result (`shot_results[].hit_flags`) name a track (a wheel), a gun and a fire, the `CRIT` event has the number of the kinds of modules and crew roles, and nothing tells whether a module is critical or destroyed. One module is an exception: the health of a vehicle the recorder destroyed is a code below 0 when its ammo rack was destroyed (`vehicle_deaths[].health` from `Vehicle.onHealthChanged`, the client's `SPECIAL_VEHICLE_HEALTH`); then there is a row 'Ammo Rack Exploded!' (the client's text) with the red icon, one of the number. An ammo rack damaged in a vehicle that lives on is not told. So the rows are 'Track(s)' ('Wheel(s)' of a wheeled vehicle), as nothing tells how many, the gun, the fire (it is not of the number) and 'Module or crew' for the rest, without an icon, with their number after it from 2 on ('Module or crew × 3'). The icons are 46 x 40, as the damage panel's: the modules' are its orange ones with the glow made white (`modules/*_white.png`), as orange and red mean critical and destroyed; the fire (`modules/fire.png`) is the damage log's (`damageLog_fire_enemy_16x16`) made larger, with the sharp flame of the death camera's (`death_cam/ignition.png`). An event of two hits has the sum of both: as many crits as hits is one each, of more the number of each hit is not known. Without the number the section has a dash and the rows only what the client named, or 'Module or crew' alone when it named nothing. Over a module of a card is the client's own tooltip of it: the page asks the view for it (`common/tooltip.js`, `HitsPageView.createToolTip`, `getTooltipData`); a maps training dummy has none. An item of a list of view models must have no field named `value`: the page's `arrayItems` takes it for Gameface's wrapping of the item.

## 3D hangar

The 3D hangar stays as the main page shows it: no other place for the vehicle, no other camera. `ui/hangar/scene.py` (`HangarScene`) is the page's while its lobby state is entered: the state opens it before the view loads and closes it when it is left, as the view closes about 0.5 s later; what the view asks for while it is closed changes nothing. While it is open:

- the hangar shows the target of the chosen hit (`HitRow.target_vehicle_descriptor`), and no vehicle when the target is not known and without a chosen hit: no hits shown (no battle, none in the battle, none through the filter) (`vehicle.py`): as the client's preview vehicle (`g_currentPreviewVehicle`) with its modules of the battle and the client's empty outfit with the national emblems, without marks of excellence on the gun (the client would draw the player's own ones of the vehicle type: while a vehicle of a battle is shown, `HangarVehicleAppearance._getThisVehicleDossierInsigniaRank` gives none, and it is put back before the hangar's own vehicle loads again; a method another mod put over it meanwhile stays); a maps training dummy as the vehicle it copies, with its default modules;
- the client's armor overlay on the vehicle (`armor.py`), the type chosen in the overlay select at the bottom of the page: the armor page's armor inspector component (`ArmorInspectorComponent`) on the vehicle's game object, put on when the hangar has loaded a vehicle (`onVehicleChanged`, the entity's `isVehicleLoaded`) and taken off when it starts to change it (`onVehicleChangeStarted`) and when the scene closes; another type is put on 0.1 s after the old one is taken off, as on the armor page. The penetration chance is of the chosen hit's shot, set as the armor page sets its attacker's (`setShellParamsFromVehicle`): the first shot of the attacker's gun (`HitRow.attacker_vehicle_descriptor`) with the hit's shell kind and premium or not (either when not known); without one the overlay is the nominal armor;
- the armor under the mouse is in the client's armor page tooltip (`armor_tooltip.py`, `ArmorTooltipWindow`). Its page tells the client its size only from its first drawing (a `ResizeObserver` set up once) and draws nothing without armor layers, so the window must be filled with armor before `load()`: a window loaded empty, or filled when it has loaded, is laid out only after the client's 3 s "Size calculation timeout". So a window is made only where the mouse ray meets armor (a collision with a material), filled, then loaded;
- the chosen hit is drawn on the vehicle (`shot.py`), its turret and gun turned as at the hit: the shell's way through its points (`hit_way.py`) with a model of the shell by its kind and caliber (`shell_model.py`), or a burst near the vehicle on the hangar's ground. The hit points are in the space of the vehicle's parts, put into the scene by the parts' nodes, again on every frame, as the nodes take a new pose some frames later;
- the shapes (`shapes.py`) are the client's debug drawer's (`DebugDrawer`), which draws after the armor overlay: the overlay covers every scene model whatever its shader;
- the camera flies to the chosen hit; the buttons of the scene bar (`camera_buttons.py`) turn on the shooter view, along the shell, and put the camera back to the hit;
- the camera is free and still between the hits' views (`camera.py`): no collisions and pitch limits of ±1.5 rad, so it looks from under the vehicle; the client's idle flight and parallax off (`FORCE_DISABLE_IDLE_PARALAX_MOVEMENT`); set again when the client sets the camera up (`onCameraSwitched`, `onVehicleChanged`). Closing the scene puts back the pitch limits, the camera into them, the collisions, the idle flight, the hangar's own vehicle;
- the page's mouse over the scene (`SceneInput`, under the other components) goes to the camera like on the client's pages (`SpaceInteractionPresenter`): drags and wheel steps to `onMoveSpace`, which fires `LOBBY_VIEW_MOUSE_MOVE`, and `onMouseOver3dScene`.

## Tests

`build.py` runs `flake8` and `pytest` (Python 2.7, `.venv`, `requirements-dev.txt`) before it builds; a failure stops the build. `models/`, `services/` and `queries/` must have at least 95 % of their branches covered (`setup.cfg`).

| Folder | Checks | Instead of the real thing |
| --- | --- | --- |
| `tests/unit` | the rules, the events, the handlers, the matching, the page's data | `FakeArchive` |
| `tests/integration` | the files in a temporary folder; the mapper, the listeners and the page on the client | stubs of the client's modules (`client_stubs.py`) |
| `tests/battles` | recordings of real battles make the expected battle (`.expected.json`, checked by eye once, written again with `--update-expected`); what holds for any battle, with the events repeated, swapped or cut off (Hypothesis) | `FakeArchive` |
| `tests/architecture` | who imports what, where errors are caught | |

There are no recordings in `tests/battles/recordings/` yet: until then only a battle made by hand (`fakes.whole_battle`) is checked. To make one: play a battle with `debug`, then `tools/trace_to_recording.py`.

## Tools

Run with `.venv\Scripts\python.exe`:

- `tools/trace_report.py <trace>...`: what is in a trace.
- `tools/trace_to_recording.py <trace> <name>`: a battle's trace as a test in `tests/battles/recordings/`.
