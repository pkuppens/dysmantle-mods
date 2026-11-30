"""Shared helpers for the mod generators in tools/.

Mods override whole game files, so each generator copies a file from unpacked/data-windows
and patches it. patch_once() fails loudly when the game text changed after an update,
instead of silently producing a mod that does nothing.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "unpacked" / "data-windows"
MODS = ROOT / "my-mods"


def read_game_file(rel: str) -> str:
    """Return the text of a vanilla game file (path relative to unpacked/data-windows), line endings untouched."""
    # newline="" keeps the original line endings (the game files mix CRLF and LF).
    with open(SRC / rel, encoding="utf-8", newline="") as f:
        return f.read()


def write_mod_file(mod: str, rel: str, text: str) -> Path:
    """Write `text` to my-mods/<mod>/<rel>, creating folders, without translating line endings. Returns the path."""
    dest = MODS / mod / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return dest


def patch_once(text: str, old: str, new: str, what: str) -> str:
    """Replace `old` by `new` in `text`, asserting `old` occurs exactly once.

    Fails loudly after a game update (pattern gone) or when text is already patched; `what` names the change in the error.
    """
    count = text.count(old)
    assert count == 1, (
        f"{what}: expected exactly 1 match, found {count}. The game was probably updated; re-check the pattern."
    )
    return text.replace(old, new)


# --- Source tracking: detect that a game update made a generated mod stale -------------------------
# A mod overrides whole files, so after a game update the mod still carries the OLD copy of every file
# it overrides. Re-deploying the mod does not fix that (deploy only copies what is in my-mods/).
# The fix is: re-unpack the game, re-run the generator, deploy again. To notice WHEN that is needed, every
# generator records the sha256 of each vanilla file it read in tools/manifests/<mod>.sources.json
# and `python tools/make_<mod>.py --check` compares the current unpacked files with that record.

MANIFESTS = ROOT / "tools" / "manifests"


def sha256_of(rel: str) -> str:
    """Hex sha256 of a vanilla game file (path relative to unpacked/data-windows)."""
    return hashlib.sha256((SRC / rel).read_bytes()).hexdigest()


def write_manifest(mod: str, rels: list[str]) -> Path:
    """Record the sha256 of each vanilla source file `rels` in tools/manifests/<mod>.sources.json, for `--check`."""
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    dest = MANIFESTS / f"{mod}.sources.json"
    data = {rel: sha256_of(rel) for rel in sorted(rels)}
    dest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return dest


def check_manifest(mod: str) -> list[str]:
    """Return one line per vanilla source file that changed or vanished since the mod was generated."""
    recorded = json.loads(
        (MANIFESTS / f"{mod}.sources.json").read_text(encoding="utf-8")
    )
    problems = []
    for rel, digest in recorded.items():
        if not (SRC / rel).exists():
            problems.append(f"MISSING  {rel}")
        elif sha256_of(rel) != digest:
            problems.append(f"CHANGED  {rel}")
    return problems


def run_check(mod: str) -> int:
    """CLI helper for `--check`: print drift, return a process exit code (0 = mod is current)."""
    problems = check_manifest(mod)
    for p in problems:
        print(p)
    print(
        f"{mod}: {'STALE, re-unpack the game and re-run the generator' if problems else 'sources unchanged since generation'}"
    )
    return 1 if problems else 0
