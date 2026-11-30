"""Generate the level-up-faster mod: a level-up needs 45% of the vanilla XP. XP only; monsters are weak-monsters.

Usage:
    uv run python tools/make_level_up_faster.py          # regenerate my-mods/level-up-faster/ + the XP table
    uv run python tools/make_level_up_faster.py --check  # exit 1 if the unpacked game changed since the last run

This script lives in tools/ and NOT in the mod folder, so it is never distributed with the mod.

The only file overridden is dysmantle/game-settings.nut, copied from the unpacked vanilla game with ONE line changed:

    vanilla:  local points = (1000+20*level)*level*level;
    mod:      local points = ((1000+20*level)*level*level) * XP_FACTOR;

The function afterwards rounds down to a multiple of 100 (vanilla code, untouched). Vanilla line endings are kept.
GetMonsterHitPointsMultiplier() stays 1.0: monster HP belongs to weak-monsters, so the two mods never share a file edit.
Output: my-mods/level-up-faster/dysmantle/game-settings.nut and docs/generated/level-up-faster-xp-table.csv.
"""

import csv
import math
import sys

from modlib import (
    ROOT,
    patch_once,
    read_game_file,
    run_check,
    write_manifest,
    write_mod_file,
)

MOD = "level-up-faster"
SETTINGS = "dysmantle/game-settings.nut"

# ---- Tuning: the only number you should need to edit --------------------------------------------
XP_FACTOR = 0.45  # XP needed per level, relative to vanilla
# ----------------------------------------------------------------------------------------------

MAX_TABLE_LEVEL = (
    100  # table range only; the game's own level cap was not found in the scripts
)

REPORT = ROOT / "docs" / "generated" / "level-up-faster-xp-table.csv"
VANILLA_LINE = "local points = (1000+20*level)*level*level;"
MODDED_LINE = f"local points = ((1000+20*level)*level*level) * {XP_FACTOR}; // level-up-faster: {XP_FACTOR:.0%} of vanilla XP"


def xp_required(level: int, factor: float) -> int:
    """Total (cumulative) XP needed to reach `level`, as GetExperiencePointsRequiredForLevel returns it.

    Same arithmetic as the game script: points = curve * factor, then rounded down to a multiple of 100.
    This is the total from level 1, NOT the cost of the single step from level-1 to level.
    """
    points = (1000 + 20 * level) * level * level * factor
    return 100 * math.floor(points / 100)


def build() -> None:
    """Write the patched game-settings.nut (one line changed from vanilla), its manifest and the XP table CSV."""
    text = read_game_file(SETTINGS)  # vanilla, never my-mods/
    # patch_once fails when the vanilla line is not found exactly once, e.g. after a game update or when
    # this file was already patched: that is the 'we really start from vanilla' check.
    text = patch_once(text, VANILLA_LINE, MODDED_LINE, "XP curve")
    write_mod_file(MOD, SETTINGS, text)
    write_manifest(MOD, [SETTINGS])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "level",
                "vanilla_total_xp",
                "modded_total_xp",
                "vanilla_step_xp",
                "modded_step_xp",
            ]
        )
        for level in range(2, MAX_TABLE_LEVEL + 1):  # level 1 always needs 0 (engine)
            w.writerow(
                [
                    level,
                    xp_required(level, 1.0),
                    xp_required(level, XP_FACTOR),
                    xp_required(level, 1.0) - xp_required(level - 1, 1.0),
                    xp_required(level, XP_FACTOR) - xp_required(level - 1, XP_FACTOR),
                ]
            )


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(run_check(MOD))
    build()
    print(
        f"{MOD}: {SETTINGS} written (XP x{XP_FACTOR}); table: {REPORT.relative_to(ROOT)}"
    )
