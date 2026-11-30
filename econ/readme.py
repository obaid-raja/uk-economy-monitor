"""Put the newest monthly note into the README, between the 'latest-note' markers.

    python -m econ.readme

Run by run_update.py and by the notes workflow whenever a file in commentary/ changes,
so the README always shows the latest note without anyone editing it by hand.
"""
import re

import pandas as pd

from econ.series import COMMENTARY, ROOT

README = ROOT / "README.md"
START, END = "<!-- latest-note:start -->", "<!-- latest-note:end -->"
NAME = re.compile(r"^\d{4}-\d{2}$")


def latest_note():
    notes = sorted(p for p in COMMENTARY.glob("*.md") if NAME.match(p.stem))
    return notes[-1] if notes else None


def update() -> bool:
    note = latest_note()
    text = README.read_text(encoding="utf-8")
    if note is None or START not in text:
        return False
    month = pd.Timestamp(note.stem + "-01").strftime("%B %Y")
    body = note.read_text(encoding="utf-8").strip()
    block = (f"{START}\n*My note for {month}. Earlier notes are in [commentary/](commentary/).*\n\n"
             f"{body}\n{END}")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    print("README updated" if update() else "README already up to date")
