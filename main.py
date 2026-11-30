#!/usr/bin/env python3
"""Donut Duel entry program.

Reads the recipe in entry.txt (kept beside this file), validates it against
the competition gate (UTF-8 text of 1 to 1000 characters, not only white
space) and against the brief's required components, then writes it to
$MAKEFUN_OUTPUT_DIR/entry.txt (default /output/entry.txt) atomically and
verifies the written bytes by reading them back.

Standard library only. Deterministic: the same entry.txt always produces
the same output file.
"""

import os
import re
import sys
import tempfile
from pathlib import Path

MAX_CHARS = 1000

# Components the brief requires the recipe text to name.
REQUIRED_TOKENS = (
    "flour",
    "yeast",
    "sugar",
    "eggs",
    "milk",
    "butter",
    "salt",
    "Glaze A",
    "Glaze B",
    "Tips:",
)

# The brief is built on exactly 1 kg of flour; the dough line must say so,
# and every staple must carry an amount ("yeast 14 g", "milk 400 ml", ...).
AMOUNT_RE = {
    name: re.compile(rf"\b{name}\s+(\d+)\s*(g|ml)\b")
    for name in ("flour", "yeast", "sugar", "salt", "butter", "milk")
}


def load_entry() -> str:
    """Return the entry text with trailing newlines removed."""
    path = Path(__file__).resolve().parent / "entry.txt"
    raw = path.read_bytes()
    text = raw.decode("utf-8")  # strict: raises on invalid UTF-8
    return text.rstrip("\n")


def validate(text: str) -> None:
    """Raise ValueError if the text fails the gate or the brief."""
    if not text.strip():
        raise ValueError("entry is only white space")
    if not 1 <= len(text) <= MAX_CHARS:
        raise ValueError(f"entry is {len(text)} characters, outside 1..{MAX_CHARS}")
    missing = [tok for tok in REQUIRED_TOKENS if tok not in text]
    if missing:
        raise ValueError(f"entry is missing required components: {missing}")
    for name, pattern in AMOUNT_RE.items():
        match = pattern.search(text)
        if match is None:
            raise ValueError(f"entry gives no amount for {name}")
        if name == "flour" and int(match.group(1)) != 1000:
            raise ValueError("entry is not built on exactly 1000 g of flour")
    if "4 eggs (200 g)" not in text:
        raise ValueError("entry does not state the eggs as 4 eggs (200 g)")
    for marker in ("1)", "2)", "3)"):
        if marker not in text:
            raise ValueError(f"entry is missing tip {marker}")


def write_output(text: str) -> Path:
    """Write text to the output entry.txt atomically; verify by re-reading."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    data = text.encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    if target.read_bytes() != data:
        raise IOError("round-trip verification failed: output differs from entry")
    return target


def main() -> int:
    text = load_entry()
    validate(text)
    target = write_output(text)
    print(f"wrote {target} ({len(text)} characters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
