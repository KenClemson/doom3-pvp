# From mod to our own game on Steam

Where we are: a modified RBDOOM-3-BFG engine (GPL-3.0) that still runs on **DOOM 3: BFG Edition's
data**, so every player must own Doom 3 on Steam. To sell it, the game must run with **none** of
id Software's files and carry none of its names or logos. The engine code can stay (it's GPL); the
art, sound, maps and game data can't.

## The rules we have to follow

1. **No id assets.** Every model, texture, sound, music track, map, font, HUD/menu graphic,
   particle, and the id-written `.def`/`.script`/`.mtr`/`.gui` files must be replaced with our own
   or licensed ones (see ASSET-LICENSES.md).
2. **No id branding.** No "DOOM", "id Software", "BFG", Doom logos, or the Doom 3 look-alike HUD in
   the name, store page or game. Rename the window title, save folder and config file (see below).
3. **GPL.** The engine is GPL-3.0, so we must offer the full source of the exact engine we ship
   (our public GitHub repo already does this; `make-package.ps1 -Publish` refuses unpushed code for
   this reason). Our own art, maps and sounds can stay closed and paid; only the code is GPL.
4. **Steam.** $100 Steam Direct fee per game. Valve's Steamworks SDK (achievements, matchmaking,
   overlay) is closed-source and doesn't mix cleanly with GPL code. Plan to ship **without**
   Steamworks at first (our own direct-IP / Tailscale joining, or a small open-source matchmaking
   server), and get legal advice before linking it in.
5. **Third-party code.** Check the licenses of the libraries in `neo/libs` and `neo/extern`
   (NVRHI, ImGui, etc.). They are permissive, but each needs its notice in our credits.

## What has to be replaced (the checklist)

Roughly in the order we'd tackle them:

| Area | Today (id's) | Ours |
|---|---|---|
| Maps / arenas | d3dm1-5, d3xpdm1-4, d3ctf1-4 | Build in TrenchBroom (RBDOOM supports it) - start with 2-3 small arenas |
| Player model + animations | Doom marine | Free CC0 character + animations (e.g. Quaternius, Mixamo-style), converted to MD5 or glTF |
| First-person hands | Doom marine fists | CC0 arms rig (see sword-animation-research.md) |
| Weapons (view + world) | pistol, machinegun, shotgun, ... | CC0 packs, or our own; sword + mace done (generated) |
| Weapon/player sounds | Doom 3 | Generated (like the sword) or CC0 packs (e.g. Kenney, freesound CC0) |
| Music | Doom 3 | Commission, or CC0/royalty-free with a commercial license |
| Textures / materials | Doom 3 | CC0 PBR textures (ambientCG, Poly Haven) - RBDOOM supports PBR |
| HUD, menus, fonts | Doom 3 GUIs, Flash (.swf) menus | Rebuild; RBDOOM has ImGui we could use for menus |
| Particles / effects | Doom 3 | Rebuild with our textures |
| Game data (`def`, `script`, `materials`) | id-written | Rewrite ours; ours already live in `doom3pvp_*` files |
| Name, icon, splash, store art | - | Pick a name, then art |

## How the project is laid out for this

- **Our engine changes**: the `neo/` code, marked with `doom3-pvp` comments.
- **Our game files** use a `doom3pvp` prefix today so they're easy to find:
  `base/def/doom3pvp_*.def`, `base/script/weapon_melee.script`, `base/materials/doom3pvp_*.mtr`,
  `base/models/doom3pvp/`, `base/sound/doom3pvp*`.
- **Generators** (`doom3pvp_tools/`) make our own models, textures and sounds from code.
- **Docs** live here in `doom3pvp_docs/`.
- **Standalone build**: `build-standalone/` is configured with `-DSTANDALONE=ON`, which makes the
  engine read `content/` instead of `base/`. The final game ships with only `content/`, so it
  works without Doom 3 installed. Until we have replacements for everything, we keep developing
  against `base/` (with Doom 3's data behind it) and move our files across as each area is done.

## Branding switches (when we have a name)

In `neo/framework/Licensee.h`, inside an `#ifdef STANDALONE` block, set:

- `GAME_NAME` - window title and error dialogs
- `SAVE_PATH` - the save folder under Documents (today `id Software\RBDOOM 3 BFG`)
- `CONFIG_FILE` - today `D3BFGConfig.cfg`
- `WIN32_WINDOW_CLASS_NAME` etc. - harmless, but nicer renamed

## Suggested milestones

1. **Keep playing with mates on the mod** (now). Add features: shields, magic, better melee.
   Everything new we make is ours, so it carries over.
2. **First own arena** in TrenchBroom, with CC0 textures. Proves the map pipeline.
3. **Own player character + hands.** Biggest visual change, and the hardest part.
4. **Own weapons and sounds** for the whole arsenal.
5. **Own HUD + menus**, then name and branding.
6. **Standalone test**: run `build-standalone` with only `content/`, with no Doom 3 installed
   (try it on a mate's PC without Doom 3). Fix whatever is still missing.
7. **Steam**: pay the fee, store page, build upload via SteamPipe (no SDK needed for that),
   publish the source link in the store description and the game's credits.

## Useful checks along the way

- `fs_copyfiles 1` copies every file the game opens into the save folder. Most of Doom 3's data
  comes from big `.resources` archives, so this mostly shows that nearly everything is still
  theirs. The real test is milestone 6: run with `content/` only and see what breaks.
- Keep ASSET-LICENSES.md up to date as we go; it's painful to reconstruct later.
