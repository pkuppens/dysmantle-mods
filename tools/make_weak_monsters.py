"""Generate the weak-monsters mod: monsters deal 45% damage and have 75% HP. Monsters only; XP is level-up-faster.

Usage:
    uv run python tools/make_weak_monsters.py            # regenerate my-mods/weak-monsters/ + the change report
    uv run python tools/make_weak_monsters.py --check    # exit 1 if the unpacked game changed since the last run
Then re-run tools/make_mana_bead_drops.py (it is built on top of these enemy files).

This script lives in tools/ and NOT in the mod folder, so it is never distributed with the mod.

What it changes, for every actors/enemies/*.xml that has them (112 of 163 files):
    <node id="damage" value="N" />          ->  round_half_up(N * DAMAGE_FACTOR)   (0 stays 0: harmless actors stay harmless)
    <node id="max_hit_points" value="N" />  ->  round_half_up(N * HP_FACTOR), at least 1

Why HP is patched per file and not via GetMonsterHitPointsMultiplier() in game-settings.nut:
that function lives in the same file as the XP curve, and a mod replaces a file as a whole, so two mods could
not both own it. Vanilla returns 1.0 (checked below), so scaling max_hit_points by the factor gives the same result.

Vanilla check: every file is read from unpacked/data-windows (the unpacked game pak), never from my-mods/,
so a number can never be scaled twice. The assertions below fail loudly when a game update changes the layout.
Output: my-mods/weak-monsters/actors/enemies/*.xml and docs/generated/weak-monsters-changes.csv (every before -> after).
"""

import csv
import re
import sys

from modlib import ROOT, SRC, read_game_file, run_check, write_manifest, write_mod_file

MOD = "weak-monsters"

# ---- Tuning: the only numbers you should need to edit -------------------------------------------
DAMAGE_FACTOR = 0.45  # monster attack damage, relative to vanilla
HP_FACTOR = 0.75  # monster max hit points, relative to vanilla
# ----------------------------------------------------------------------------------------------

ENEMIES = "actors/enemies"
REPORT = ROOT / "docs" / "generated" / "weak-monsters-changes.csv"
# One attribute per line in the game XML, e.g.  <node id="damage" value="16" />
ATTRS = {"damage": DAMAGE_FACTOR, "max_hit_points": HP_FACTOR}


def scale(vanilla: int, factor: float) -> int:
    """Round half up (not Python's banker's rounding), never below 1 for a non-zero vanilla value."""
    if vanilla == 0:
        return 0
    return max(1, int(vanilla * factor + 0.5))


def check_vanilla_settings() -> None:
    """Qualify the premise 'HP via max_hit_points == HP via the multiplier': vanilla multiplier must be 1.0."""
    settings = read_game_file("dysmantle/game-settings.nut")
    m = re.search(
        r"function GetMonsterHitPointsMultiplier\(\)\s*\{\s*return ([0-9.]+);", settings
    )
    assert m and float(m.group(1)) == 1.0, (
        "vanilla GetMonsterHitPointsMultiplier() is no longer 1.0; re-think the HP approach"
    )


def patch_enemy(text: str, name: str, rows: list[list]) -> str:
    """Scale the `damage` and `max_hit_points` nodes of one enemy XML (`text`, from file `name`).

    Appends one [file, attribute, vanilla, factor, modded] row per change to `rows` (the CSV report).
    Returns the patched text.
    """
    for attr, factor in ATTRS.items():
        pattern = re.compile(rf'(<node id="{attr}" value=")([0-9]+)(")')
        found = pattern.findall(text)
        # Qualify: exactly one occurrence, so we cannot scale a second (e.g. per-phase) value by accident.
        assert len(found) == 1, (
            f"{name}: expected exactly 1 '{attr}' node, found {len(found)}"
        )
        vanilla = int(found[0][1])
        modded = scale(vanilla, factor)
        rows.append([f"{ENEMIES}/{name}", attr, vanilla, factor, modded])
        text = pattern.sub(lambda m: f"{m.group(1)}{modded}{m.group(3)}", text, count=1)
    return text


def build() -> int:
    """Write a scaled copy of every enemy file that has damage/HP, plus the CSV report and the source manifest.

    Returns the number of enemy files written.
    """
    check_vanilla_settings()
    rows: list[list] = []
    sources = ["dysmantle/game-settings.nut"]
    for src in sorted((SRC / ENEMIES).glob("*.xml")):
        rel = f"{ENEMIES}/{src.name}"
        text = read_game_file(rel)  # vanilla, line endings preserved
        if (
            'id="damage" value=' not in text
            and 'id="max_hit_points" value=' not in text
        ):
            continue  # not a monster stat file; leave vanilla alone
        write_mod_file(MOD, rel, patch_enemy(text, src.name, rows))
        sources.append(rel)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "attribute", "vanilla", "factor", "modded"])
        w.writerows(rows)
    write_manifest(MOD, sources)
    return len(sources) - 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(run_check(MOD))
    print(
        f"{MOD}: {build()} enemy files written (damage x{DAMAGE_FACTOR}, HP x{HP_FACTOR}); report: {REPORT.relative_to(ROOT)}"
    )
