# Modding notes (findings, gotchas)

Verified = read in the unpacked game data or seen in vanilla code. Untested = nothing here has been run in the game yet.

## Gotchas

- **`nx-pak-tool.exe` extracts next to the pak, not into the current directory.** Running it on the Steam pak creates `<Steam>\DYSMANTLE\data-windows\` inside the game folder. A loose folder there could shadow the pak. Copy the pak into `unpacked\` first and extract there, or move the result out (done once; the Steam folder is clean again). Extraction takes about 45 s.
- A mod replaces a file **as a whole**. Two mods that override the same path do not merge: the later one silently wins. Always check `my-mods/*/` for overlapping paths before adding a mod (see "File ownership" below).
- `python -I` ignores the script directory, so `tools/*.py` cannot import `modlib` with it. Run them as `python tools/make_x.py` (or `uv run python tools/make_x.py`).
- **Stale generated mods after a game update.** A mod carries a full copy of every file it overrides, so a game update does not reach it, and re-deploying does not help (deploy only copies the mod). Procedure: re-unpack the game, run `python tools/make_<mod>.py --check` (compares sha256 of the vanilla files with `tools/manifests/<mod>.sources.json`; exit 1 = stale), re-run the generator, then `scripts/deploy-mods.ps1`. The asserts in the generators additionally fail loudly when a pattern vanished.
- `deploy-mods.ps1` used to only add and overwrite: files deleted from a mod in the repo stayed in `Documents\DYSMANTLE Mods\<mod>` and kept overriding the game. It now replaces each mod folder.
- The old generator wrote files with `Path.write_text`, which converted LF to CRLF on Windows (whole-file diffs against vanilla), and `max(1, ...)` turned damage 0 (harmless actors such as `tomb-guard`, `mortarpod`, `gantry-boss`) into 1. `modlib.write_mod_file` keeps line endings and the new generator keeps 0 at 0.
- Grepping the whole `unpacked/` tree for binary strings is slow (1.5 GB). Restrict with `--include` or search `.nut`/`.xml` only.

## File ownership (which mod overrides what)

Canonical version with load order and third-party policy: `docs/mod-design.md`. The table below is the short form.

| Path | Owner |
|------|-------|
| `dysmantle/game-settings.nut` | level-up-faster (XP curve only). Also the only per-stage-entry script hook found, see below. Monster HP is no longer done here (see weak-monsters), so the file has one owner |
| `actors/enemies/*.xml` | weak-monsters (`damage` x0.45, `max_hit_points` x0.75, 112 files). mana-bead-drops overrides 18 of these too, built on top of the weak-monsters versions, so it loads after it (priority 1) |
| `actors/objects/campfire.xml`, `dysmantle/recipes.xml` | campfire-fast-travel (recipes.xml also holds the Storage Box Upgrade cost change: 20 mana beads -> 20 scrap metal) |


## Campfire fast travel (how vanilla does it)

- Gated by DLC1 (`requires_iap="DLC1"`) on the recipes `TRANSMITTER_CAMP_FAST_TRAVEL` (install at a link tower, level 1, 15 mana beads + 5 electronics) and `CAMP_UPGRADE_FAST_TRAVEL` ("Smoke Signal", level 5, 1 mana shard + 10 wood), and on the quests `campfire-fast-travel-*.nut`.
- Engine-side switches (the Camp UI is compiled into `prog.dll`, `ui/Campfire.xml` only holds the hidden `FastTravel` button): the feature `CAMPFIRE_FAST_TRAVEL` (`Game_SetFeatureAvailable`) and the stage key-value `always_allow_campfire_fast_travel`. Vanilla DLC1 quest scripts set the latter to `false` to force the story route, which suggests `true` means "always allowed".
- `always_allow_campfire_fast_travel` appears only in DLC1 data (`quests/dlc_1_main.nut`, `link-tower-30s.xml`, `stages/dlc1/chunk-*.stage`), never set to `true` anywhere. So its exact effect on the main island is a guess; the campfire-fast-travel mod sets it to `true` and also un-gates the vanilla recipe route as a fallback.
- Vanilla quest `campfire-fast-travel-main-island.nut` treats `Game_IsRecipeCrafted("TRANSMITTER_CAMP_FAST_TRAVEL")` as "transmitter installed". The mod therefore crafts that recipe from the campfire rest script too (untested). Recipe texts: Smoke Signal = travel *to* a campfire from a link tower; Triangulation = travel *between* campfires in a link tower area.
- Recipe `COMPASS` (level 10, after Link Tower Toolkit) is required for the Camp menu's Fast Travel button: until crafted the button is locked with "Invent Compass to unlock Fast Travel" (engine string). Then, without the flag above, "Install Campfire Triangulation Transmitter ...". The mod crafts it via `Game_CraftRecipe("COMPASS")` (as vanilla `OnSetupNewGame` does for test games).

## Script hooks that exist

- Enemy script `OnDeath(so_actor)` exists in the engine, but a bead drop hooked into `common.nut` **never fired in game** for ordinary monsters. Do not rely on it.
- `GetMonsterHitPointsMultiplier()` in `game-settings.nut` is polled on every stage entry, usable as a "run on stage load" hook, but only one mod can own that file.
- Quest scripts get `OnActorStartDying(actor)` (see `quests/quest-api.txt`), but only while the quest is active.
- Vanilla pattern to give materials: `Game_SpawnMaterials(so_self, Game_GetPrimaryPlayerActor(), "2xIRON")`.
- Tower APIs: `Game_IsTowerActivated(id)`, `Game_GetTowerAreaLevel(id)`, `Game_IsTransmitterInstalled(tower_id, recipe_id)`. There is no "which tower covers this actor" call; tower ids are stage object ids (e.g. `DLC1_TOWER_A`).

## Drops

- Engine-driven from actor XML keys: `drops_material_id` (always) and `drops_random_material_id` (one random pick from the list; repeat an id to weight it, e.g. `IRON,IRON,IRON,STEEL`).
- `MANA_BEAD` vanilla sources: `mana-spirit` (always), mana props/crystals, farming. Ordinary monsters drop scrap/plastics etc.
