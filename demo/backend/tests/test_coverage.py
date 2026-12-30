"""The home page prints each "absent" field with "0 entries". It listed library
science, sociology and anthropology that way while the same reply counted 39
entries in them (audit of 2026-12-22, W2 and BO-9)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402

HOME_LOCALE = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales" / "home.tsx"


def test_absent_fields_in_the_agreed_order():
    body = main.compute_coverage()
    assert body["absent"] == [
        "Chemistry, and mathematics beyond mathematics education",
        "The earth sciences beyond one geoscience journal",
        "Law beyond one law-and-technology journal",
        "Engineering beyond robotics and industrial engineering"]
    assert body["absent_checked"] == "2026-12-30"


def test_no_absent_field_has_a_folder_with_entries():
    covered = {f["field"]: f["label"] for f in main.compute_coverage()["fields"]}
    for name, words in main.ABSENT.items():
        assert words, name
        for folder, label in covered.items():
            parts = set((folder + " " + label).lower().replace("/", " ").replace("-", " ").split())
            hits = [w for w in words if any(p.startswith(w) for p in parts)]
            assert not hits, f"{name!r} is listed as absent, but {folder}/ has entries"


def test_no_absent_field_has_a_journal_named_after_it():
    """Marketing and nursing were still listed after their journals had been added:
    the folders were management/ and medical/, so the test above passed."""
    slugs = [e.path.stem for e in main.the_corpus().entries]
    for name, words in main.ABSENT.items():
        if " beyond " in name:
            continue
        hits = [s for s in slugs if any(p.startswith(w) for p in s.split("-") for w in words)]
        assert not hits, f"{name!r} is listed as absent, but there are {hits}"


def test_every_folder_has_a_label():
    unlabelled = [f["field"] for f in main.compute_coverage()["fields"] if f["field"] not in main.FIELD_LABELS]
    assert not unlabelled, f"add to FIELD_LABELS: {unlabelled}"


def test_every_absent_field_has_a_chinese_name():
    source = HOME_LOCALE.read_text(encoding="utf-8")
    missing = [n for n in main.ABSENT if f'"{n}":' not in source and f"{n}:" not in source]
    if len(missing) == len(main.ABSENT):
        pytest.skip("locales/home.tsx has none of the new names yet: the front-end change of the same "
                    "audit adds them; this test is active once it is merged")
    assert not missing, f"no Chinese name in ABSENT_ZH for: {missing}"
