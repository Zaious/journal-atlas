"""fit_score.py's description of a paper: the JSON file, the flags, and both.

Until 2026-12-25 a file made --topics, --word-count, --apc-budget, --require-oa
and --fields count for nothing, without a word, and "topics": "nursing" was read
letter by letter.
"""

import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402


@pytest.fixture
def paper(tmp_path, monkeypatch):
    def build(data, *flags):
        argv = ["fit_score.py", *flags]
        if data is not None:
            (tmp_path / "p.json").write_text(json.dumps(data), encoding="utf-8")
            argv += ["--paper-json", str(tmp_path / "p.json")]
        monkeypatch.setattr(sys, "argv", argv)
        return fit_score.build_paper(fit_score.parse_args())
    return build


FILE = {"topics": ["corporate finance"], "methodology": "quantitative", "word_count": 30000,
        "apc_budget": 5000, "ai_usage": "none", "fields": ["economics"], "irb": True}


@pytest.mark.parametrize("flags,attribute,value", [
    (["--topics", "banking, trade"], "topics", ["banking", "trade"]),
    (["--methodology", "qualitative"], "methodology", "qualitative"),
    (["--word-count", "90000"], "word_count", 90000),
    (["--character-count", "9000"], "character_count", 9000),
    (["--apc-budget", "0"], "apc_budget", 0),
    (["--require-oa"], "oa_required", True),
    (["--ai-usage", "drafting"], "ai_usage", "drafting"),
    (["--fields", "hci,education"], "fields", ["hci", "education"]),
    (["--manuscript-languages", "Chinese"], "manuscript_languages", ["Chinese"]),
    (["--multilingual-venues", "last"], "multilingual_venues", "last")])
def test_a_flag_wins_over_the_file(paper, flags, attribute, value):
    got = paper(FILE, *flags)
    assert getattr(got, attribute) == value
    # and changes nothing else
    alone = paper(FILE)
    assert {k: v for k, v in vars(got).items() if k != attribute} == {k: v for k, v in vars(alone).items() if k != attribute}


def test_a_flag_that_was_not_given_leaves_the_file_alone(paper):
    got = paper({**FILE, "oa_required": True}, "--word-count", "100")
    assert got.oa_required is True and got.apc_budget == 5000 and got.irb is True


def test_a_string_is_a_comma_separated_list(paper):
    got = paper({"topics": "nursing, moral distress", "fields": "medical", "sensitive_content": "mental health"})
    assert got.topics == ["nursing", "moral distress"]
    assert got.fields == ["medical"] and got.sensitive_content == ["mental health"]


def test_a_number_given_as_text_is_a_number(paper):
    assert paper({"topics": ["x"], "word_count": "7,000", "apc_budget": "0"}).word_count == 7000
    assert paper({"topics": ["x"], "apc_budget": "0"}).apc_budget == 0
    assert paper({"topics": ["x"], "word_count": ""}).word_count is None


@pytest.mark.parametrize("data,flags", [
    ({"topics": ["x"], "word_count": "about seven thousand"}, []),
    ({"topics": ["x"], "word_count": -5}, []),
    ({"topics": 7}, []),
    ({"topics": ["x"]}, ["--apc-budget", "-1"]),
    (["nursing"], [])])
def test_a_value_that_cannot_be_meant_stops_the_script(paper, capsys, data, flags):
    with pytest.raises(ValueError):
        paper(data, *flags)
    assert fit_score.main() == 2
    assert capsys.readouterr().err.startswith("ERROR: ")


def test_a_name_nobody_reads_is_reported(paper, capsys):
    paper({"topics": ["x"], "wordcount": 7000})
    assert "not read from p.json: wordcount" in capsys.readouterr().err


def test_topics_or_a_file_is_required(paper):
    with pytest.raises(SystemExit):
        paper(None, "--word-count", "100")
    assert paper(None, "--topics", "a,b").topics == ["a", "b"]
