"""The counts the documentation states as current must match the corpus.

See sync_counts.py: a current count is wrapped in <!--n:key-->…<!--/n--> and
written by the script. This fails CI when one has gone stale after entries
were added, or when a marker names a count the script does not know.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sync_counts  # noqa: E402


def test_marked_counts_match_the_corpus():
    problems = sync_counts.sync(check=True)
    assert not problems, "stale counts; run python skills/journal-atlas/scripts/sync_counts.py\n" + "\n".join(problems)


def test_the_documents_actually_carry_markers():
    """A gate with nothing to check passes forever; make sure it has work."""
    marked = sum(
        len(sync_counts.MARKER.findall((sync_counts.REPO / rel).read_text(encoding="utf-8")))
        for rel in sync_counts.DOCUMENTS
    )
    assert marked >= 10, f"only {marked} marked counts across {sync_counts.DOCUMENTS}"


def test_every_corpus_folder_has_a_row_in_the_per_field_table():
    """A new folder of entries must get a row; otherwise the table silently
    leaves those entries out while its numbers still look current."""
    readme = (sync_counts.REPO / "README.md").read_text(encoding="utf-8")
    keys = set(sync_counts.MARKER.findall(readme))
    marked = {k for k, _ in keys}
    missing = [
        f"{metric}_{sync_counts.folder_key(folder)}"
        for folder in sync_counts.folders()
        for metric in sync_counts.FOLDER_METRICS
        if f"{metric}_{sync_counts.folder_key(folder)}" not in marked
    ]
    assert not missing, "README per-field table lacks markers: " + ", ".join(missing)


def test_a_manifest_without_the_count_sentence_is_reported(tmp_path, monkeypatch):
    """JSON holds no marker, so a reworded sentence must not pass unnoticed."""
    (tmp_path / "x.json").write_text('{"d": "over 399 venue profiles"}', encoding="utf-8")
    (tmp_path / "y.json").write_text('{"d": "many venues"}', encoding="utf-8")
    monkeypatch.setattr(sync_counts, "REPO", tmp_path)
    monkeypatch.setattr(sync_counts, "DOCUMENTS", [])
    pattern = sync_counts.PLAIN_COUNTS[".claude-plugin/plugin.json"]
    monkeypatch.setattr(sync_counts, "PLAIN_COUNTS", {"x.json": pattern, "y.json": pattern})
    problems = sync_counts.sync(check=False)
    assert len(problems) == 2 and "399" in problems[0] and "is gone" in problems[1]
    assert str(sync_counts.compute()["total"]) in (tmp_path / "x.json").read_text(encoding="utf-8")
