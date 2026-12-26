# Armor Hits by Sagtary

See every hit of your battles on your tank in the hangar: where you were hit, where your shells went, and why.

![Hits on me: the shell's way, the shooter, the armor and the angle](docs/screen-on-me.jpg)

<p>
  <img src="docs/screen-by-me.jpg" width="49%" alt="Hits by me: a ricochet off the turret">
  <img src="docs/screen-shooter-view.jpg" width="49%" alt="Shooter view: the camera along the shell">
</p>

## Features

- **On me / By me**: hits you received and dealt in one list in battle order, filtered by side and by damage, blocked, ricochet, no damage; kills are marked.
- **3D way of the shell** on the tank, turret and gun turned as at the moment of the hit.
- **Shooter view**: the camera looks along the shell.
- **Minimap** of the battle at the moment of the hit: vehicles with their names, health and gun directions, the line of the shot, zoom.
- **Details**: damage, penetration and its chance, armor, impact angle, distance, damaged modules and crew.
- **Game's armor views** and armor tooltip for the shell of the hit.
- **Battles kept** for the session or on disk, by mode: Random, Competitive, Training, Fun and events, Other.

## Installation

Without the archive: install [OpenWG Gameface](https://gitlab.com/openwg/wot.gameface) and
[ModsList API](https://gitlab.com/wot-public-mods/mods-list), then copy `sagtary.armor_hits_<version>.wotmod` into
`[WoT game directory]/mods/2.4.2.2/`.

Updating from an earlier version: delete the old `sagtary.armor_hits_<version>.wotmod` from that folder.

## Requirements

- World of Tanks EU 2.4.2.2
- [OpenWG Gameface](https://gitlab.com/openwg/wot.gameface) and
  [ModsList API](https://gitlab.com/wot-public-mods/mods-list), included in the archive

## FAQ

**My last battle is not in the list.** Its mode is set to **Off** in **Keep battles** (the gear next to the battle list). By default the battles of all modes are kept until the game closes. Settings made by a version before 2.0.0 stay: there Training, Fun and events, and Other were **Off** by default.

**My saved battles from a version before 2.0.0 are gone.** Version 2.0.0 does not show them: it keeps battles in a new format. The old files stay in `mods/sagtary_armor_hits/hits/`; delete them if you do not need them.

**Where are the saved battles?** In `mods/sagtary_armor_hits/battles/` in the game folder, a file for each battle. The last 50 are read when the game starts, older ones with **Show More** at the end of the battle list.

**No Armor Hits button.** Check that all three mods are in the game's `mods/2.4.2.2/` folder (see Installation).

## Report a bug

[Create an issue](https://github.com/pavel-bolhovitin/wot-armor-hits/issues/new/choose) and pick **Bug report** or
**Idea**. No GitHub account? Write in the comments on WGMods.

## For developers

```text
C:\Python27\python.exe build.py            # build/sagtary.armor_hits_<version>.wotmod
C:\Python27\python.exe build.py --install  # also copy it into the game; WOT_DIR sets the game folder
```

Code layout: [docs/architecture.md](docs/architecture.md). License: [MIT](LICENSE).
