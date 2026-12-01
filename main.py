#!/usr/bin/env python3
"""Donut Duel — pillow donuts from 1 kg of high-protein flour.

The competition entry is the recipe stored in ``entry.txt`` next to this
file.  This program is its delivery mechanism: it reads the recipe, checks
that every element the brief demands is really there (the kilo of flour,
the eggs, the tangzhong, both glazes and the numbered tips), and then
publishes the recipe, unchanged, to ``entry.txt`` inside the output
directory named by ``MAKEFUN_OUTPUT_DIR`` (default ``/output``).

Only the Python standard library is used, and the program is fully
deterministic: same input file, same published bytes.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY_FILE = HERE / "entry.txt"

# The gate: a non-empty UTF-8 text of at most one thousand characters.
CHAR_LIMIT = 1000

# Ingredients whose quantity the recipe must state, with the unit it uses.
MEASURED = {
    "flour": "g",
    "yeast": "g",
    "sugar": "g",
    "salt": "g",
    "butter": "g",
    "milk": "ml",
}

# Phrases that mark the structural parts of the recipe.
SECTION_MARKERS = ("Tangzhong:", "Glaze A", "Glaze B", "Tips:")


def read_recipe() -> str:
    """Load entry.txt as text, dropping any trailing blank lines."""
    if not ENTRY_FILE.is_file():
        raise SystemExit(f"missing recipe file: {ENTRY_FILE}")
    return ENTRY_FILE.read_text(encoding="utf-8").rstrip("\n")


def _quantity(text: str, ingredient: str) -> int | None:
    """Return the amount stated for *ingredient*, or None if unstated."""
    unit = MEASURED[ingredient]
    found = re.search(rf"{ingredient}\s+(\d+)\s*{unit}\b", text)
    return int(found.group(1)) if found else None


def problems_with(text: str) -> list[str]:
    """Collect every way *text* falls short of the brief; [] means valid."""
    problems: list[str] = []

    if not text.strip():
        return ["the recipe is blank"]
    if len(text) > CHAR_LIMIT:
        problems.append(f"{len(text)} characters exceeds the {CHAR_LIMIT} limit")

    # The dough is built on exactly one kilogram of strong flour.
    flour = _quantity(text, "flour")
    if flour is None:
        problems.append("no flour amount is stated")
    elif flour != 1000:
        problems.append(f"flour is {flour} g, not the required 1000 g")

    # Every other staple needs its amount too.
    for ingredient in MEASURED:
        if ingredient != "flour" and _quantity(text, ingredient) is None:
            problems.append(f"no amount is stated for {ingredient}")

    # Eggs are specified by count and weight.
    if "4 eggs (200 g)" not in text:
        problems.append("the eggs are not given as '4 eggs (200 g)'")

    # Tangzhong, both glazes and the tips section must all be present.
    for marker in SECTION_MARKERS:
        if marker not in text:
            problems.append(f"missing section: {marker}")

    # The tips are a numbered trio.
    tips_tail = text.partition("Tips:")[2]
    for number in (1, 2, 3):
        if f"{number})" not in tips_tail:
            problems.append(f"tip {number} is missing")

    return problems


def publish(text: str) -> Path:
    """Write *text* to the output entry.txt and confirm the bytes landed."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "entry.txt"
    destination.write_text(text, encoding="utf-8")
    if destination.read_bytes() != text.encode("utf-8"):
        raise SystemExit("verification failed: published file differs")
    return destination


def run(argv: list[str]) -> int:
    recipe = read_recipe()
    problems = problems_with(recipe)
    if problems:
        for problem in problems:
            print(f"invalid entry: {problem}", file=sys.stderr)
        return 1
    if "--check" in argv:
        # Validation-only mode: report and stop before publishing.
        print(f"entry is valid ({len(recipe)} characters)")
        return 0
    destination = publish(recipe)
    print(f"published {destination} ({len(recipe)} characters)")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
