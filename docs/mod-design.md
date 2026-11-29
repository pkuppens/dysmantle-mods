# Mod design

How the mods in `my-mods/` fit together: guidelines every mod follows, who owns which game file, in which order mods load, and how to stay compatible with mods made by other people. `docs/modding-notes.md` holds verified game facts; this file holds the *design decisions*.

Status legend: **verified** = seen in game; **assumed** = reasoned from the files or the kit, not tested.

## 1. How a mod takes effect (the facts the design rests on)

- A mod file replaces the game file at the same path **as a whole**. Two mods that override one path never merge: one wins and the other silently loses (verified, `modding-notes.md`).
- `load_priority` in `mod-info.xml` orders mods; **a higher number loads later and wins** an overlap. This is the repo's working assumption (the issue templates and the campfire generator rely on it); the kit README does not document it. **Assumed.**
- What happens at *equal* priority is **not known** (probably the order in `active-mods.xml`). Do not rely on it: give mods that overlap different priorities.
- A deployed mod does nothing unless `%APPDATA%\10tons\DYSMANTLE\active-mods.xml` lists it with `enabled="true"` (verified, open issue #1).
- A mod carries a full copy of each vanilla file it overrides, so a game update does not reach it. Re-unpack, `--check`, regenerate, redeploy (`modding-notes.md`).

## 2. Guidelines for every mod (apply to my mods first, then to new ones)

| # | Rule | Why |
|---|------|-----|
| 1 | **One owner per game file.** Before touching a path, check section 4 and `git ls-files my-mods`. If the path is owned, extend the owner or use a different hook; do not add a second override. | No merge exists. |
| 2 | **One concern per mod.** A mod does one thing a player can switch on or off (damage/HP, XP, drops, travel). | The 0.2.0 split of level-up-faster was exactly this: monster HP and XP were two concerns in one mod. |
| 3 | **Generated mods start from vanilla only.** Generators read `unpacked/data-windows/`, never `my-mods/`, so a number can never be scaled twice. Use `patch_once()` and asserts so a game update fails loudly. | Idempotent builds, no silent no-ops. |
| 4 | **Stacking is the exception and must be declared** (section 5): the mod says so in `description`, in its generator docstring, in the README row and in this file. | A stacked mod secretly carries another mod's change. |
| 5 | **Generators live in `tools/`, never in the mod folder**, and take their tuning numbers from constants at the top. Generated files are never hand-edited; change the generator and rerun. | Mod folders are distributed as-is. |
| 6 | **Every generator supports `--check`** and writes `tools/manifests/<mod>.sources.json`. (Done for weak-monsters and level-up-faster; the others still need it.) | Detect stale mods after a game update. |
| 7 | **Keep line endings** (`write_mod_file`) and keep 0 at 0 when scaling. | Small diffs against vanilla; harmless actors stay harmless. |
| 8 | **`mod-info.xml` is hand-written** with: `required_program_id` DYSMANTLE, `required_mod_api_version` 1, `mod_version`, `title`, `author`, `description`, `tags`, `load_priority`. Description is for players: plain, no personal data. | Without it `deploy-mods.ps1` skips the folder. |
| 9 | **Versioning** (`x.y.z`): 0.0.z untested/alpha, 0.y.z works/beta, 1.0.0+ released on the Workshop. A change another mod depends on bumps the minor. | Matches the issue templates. |
| 10 | **Priority bands**, see section 3. | One predictable order. |
| 11 | **Replaced mods are deleted, not left disabled** once the replacement is verified in game. | `campfire-fast-travel` still overlaps `campfire-network` in two files. |
| 12 | **Public mods** get `preview.jpg` (400x400), a final description, and no local paths in any file. | Workshop requirements. |
| 13 | **Record findings** (a gotcha, a verified behaviour) in `modding-notes.md`, and the owner of any new path in section 4. | The next session must not rediscover it. |

### Known deviations from these rules (to fix, none urgent)

- `faster-crafting`, `faster-farming`, `campfire-*` have no `--check` and no manifest (rule 6).
- `campfire-fast-travel` is superseded but still in the repo (rule 11).
- `mana-bead-drops` stacks weak-monsters (rule 4). It is declared; the cleaner fix is section 5.2.
- `easy-mode-draft` overrides `game-settings.nut`, which level-up-faster owns. It has no `mod-info.xml`, so it is never deployed; keep it that way or retire it.

## 3. Load order and priority bands

| Band | `load_priority` | Use for | Mods today |
|------|-----------------|---------|-----------|
| Base | 0 | Independent mods that overlap nobody | weak-monsters, level-up-faster, faster-crafting, faster-farming, campfire-fast-travel |
| Builds on | 1 to 9 | A mod that **embeds** another mod's files and must load after it. Use base priority of the mod it builds on, plus 1 | mana-bead-drops (1, builds on weak-monsters) |
| Win over others | 100 to 299 | A mod that must beat popular Workshop mods on the same files (assumed: Better Tools declares 100) | campfire-network (200) |

Rule: **if mod B embeds a file of mod A, B's priority must be strictly higher than A's.**

### Why mana-bead-drops loads *after* weak-monsters (and not before)

Both mods override the same 18 enemy files, and the later one replaces the earlier one as a whole.

```
vanilla enemy.xml  --(weak-monsters: damage, max_hit_points)-->  weak enemy.xml
weak enemy.xml     --(mana-bead-drops: drops_random_material_id)-->  weak + beads enemy.xml
```

mana-bead-drops is *built from* the weak-monsters file, so its file contains both changes. Consequence of each order:

| Order | Result for the 18 files |
|-------|-------------------------|
| weak-monsters (0) then mana-bead-drops (1) | Weak stats **and** bead drops. Correct. |
| mana-bead-drops (1) then weak-monsters (0) | Weak stats, **no beads**: weak-monsters' copy wins and contains no drop change. |
| weak-monsters **disabled**, mana-bead-drops on | Beads drop, but those 18 monsters also get the weak stats (the other 94 stay vanilla). Inconsistent; the description tells the player to enable both. |

So the drops mod cannot load *before* the health/damage mod. Keep priority 1 > 0. The proper way to make the order irrelevant is section 5.2.

## 4. File ownership

| Path | Owner | Also overridden by | Resolution |
|------|-------|--------------------|------------|
| `dysmantle/game-settings.nut` | level-up-faster (XP line only) | easy-mode-draft (not deployed) | one owner when deployed. HP multiplier deliberately **not** used (weak-monsters patches `max_hit_points` per file instead) |
| `actors/enemies/*.xml` (112 files) | weak-monsters | mana-bead-drops (18 of them) | stacked, see 3 and 5 |
| `actors/objects/campfire.xml`, `dysmantle/recipes.xml` | campfire-network | campfire-fast-travel | replacement; never enable both |
| `actors/interactives/stage-leave-enter-trigger-dlc1-enter.xml`, `quests/dlc_1_main.nut` | campfire-network | none | |
| `dysmantle/material-types.xml` | faster-crafting | none | |
| `dysmantle/seeds.xml` | faster-farming | none | |

Keep this table the single truth; `modding-notes.md` links here.

### Cross-mod effects without a shared file

These are balance interactions, not conflicts, but they matter when tuning:

- **weak-monsters x level-up-faster**: weaker monsters die faster, and a level costs 45% of the XP. Together levelling is much faster than either alone. Retune one factor when changing the other.
- **mana-bead-drops x campfire-network**: beads fund the vanilla transmitter (15 beads); campfire-network makes the transmitter cheap, so the beads matter less for travel. Beads still fund other recipes.
- **mana-bead-drops x faster-farming**: beads are also a farming product; faster farming makes drops less necessary.

## 5. Design decisions

### 5.1 Why XP and monster strength are separate mods
Different concerns, different files, no shared state. Player can take faster levelling without weaker monsters. Result: `game-settings.nut` has one owner.

### 5.2 Decision pending: replace the stacking with one enemy-XML generator
Today mana-bead-drops depends on weak-monsters' output and priority. The cleaner design, already in `ideas-and-tasks.md`:

- One generator owns `actors/enemies/*.xml` and applies **switches**: `weak_stats` (damage/HP) and `bead_drops`. It writes one mod per switch combination actually wanted, or one mod with the switches fixed at build time.
- Then no mod embeds another's files, order stops mattering, and the ownership table stays one row per path.
- Cost: you cannot toggle drops and stats independently in game without shipping one mod per combination. Acceptable while there are only two switches.

Until then, section 3 is the contract.

### 5.3 Hook scarcity: `GetMonsterHitPointsMultiplier()`
It is the only per-stage-entry hook found and lives in `game-settings.nut`, which has one owner. Any future "run on stage load" feature must go in a shared generated `game-settings.nut` (ideas list), not in a second override.

## 6. Compatibility with other people's mods

I do not control the Workshop mods in `docs/active-mods.reference.xml` (only IDs are recorded, not titles). Assumptions and policy:

**Which files are likely to collide.** Mods that change monsters (`actors/enemies/*.xml`), levelling (`game-settings.nut`), recipes (`dysmantle/recipes.xml`), items (`items/**`), campfires, or loot. These are the same files my mods override.

**Policy when a collision exists:**

1. Prefer a *different* file or hook (rule 1).
2. If the other mod only changes numbers (damage, HP, drops) in a file I also override, whoever loads later wins **all** of that file. Decide per file which mod matters more and set `load_priority` accordingly: base 0 is "yield", 100+ is "win".
3. Never silently carry someone else's file. If I must replace a file a Workshop mod also changes, say so in the description ("conflicts with ...").
4. I do not copy Workshop mods into this repo or ship their files.

**What each of my mods yields or wins:**

| Mod | Stance | Because |
|-----|--------|---------|
| weak-monsters, mana-bead-drops | yield (0 / 1) | monster stats are a taste; a dedicated monster mod should win |
| level-up-faster | yield (0) | a single line changed, but the whole file is replaced; if another mod owns the file, mine is lost |
| campfire-network | win (200) | the DLC1 gating must be undone in whole files; otherwise the vanilla quest turns the feature off again |
| faster-crafting, faster-farming | yield (0) | numeric tweaks |

**Per-update checklist for a new or changed Workshop mod:**

1. Does it override any path listed in section 4? (compare the mod's files with `git ls-files my-mods`)
2. If yes, which mod should win, and does the load priority say so?
3. Test in isolation first (only that mod), then with the normal set. Check `active-mods.xml`.
4. Record the finding here: path, other mod ID, resolution.

**Known unknowns** (test before relying on them): tie-breaking at equal `load_priority`; whether `load_priority` applies across Workshop (`3...` IDs) and `docs://` mods the same way; titles and file lists of the Workshop mods in `active-mods.reference.xml` (one is believed to be Better Tools at priority 100 per the campfire generator comment).

## 7. Adding a mod: quick path

1. Open an issue from the **Create new mod** template; fill the conflict check against section 4 and the Workshop list.
2. Pick a priority band (section 3). If you embed another mod's file, you must be higher than it.
3. Write `mod-info.xml`, the generator with `patch_once()`, `--check` and a manifest.
4. Add the mod's paths to the ownership table and any stacking to section 3, then update the README row.
5. Test in isolation, then with the normal mod set.
