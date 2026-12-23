"""What an author has to know before submitting, as the entries state it."""
import fit_score
import pytest
import venue_terms

TERMS = venue_terms.all_terms()


def fee(**journal):
    base = {"apc_usd_oa": None, "apc_other": None, "apc_usd_subscription": None, "oa_model": fit_score.OA_UNKNOWN, "has_subscription_path": False}
    return lambda content="": venue_terms.fee_terms(content, {**base, **journal})


SUBSCRIPTION = dict(oa_model=fit_score.OA_HYBRID, has_subscription_path=True, apc_usd_subscription=0, apc_usd_oa=3000)


def test_a_hybrid_journal_is_free_by_subscription_unless_it_charges_to_submit():
    assert fee(**SUBSCRIPTION)()["pay"] == "no"
    charged = fee(**SUBSCRIPTION)("| **Submission fee** | USD 1,250, non-refundable ([source](https://example.org)) |")
    assert (charged["pay"], charged["submission"]) == ("yes", "USD 1,250")
    assert fee(**SUBSCRIPTION)("| **Submission fee** | None: no fees ([source](https://example.org)) |")["pay"] == "no"
    assert fee(**SUBSCRIPTION)("| **Submission fee** | *(pending)* |")["pay"] == "no"


def test_what_is_not_known_is_not_called_free():
    assert fee()()["pay"] is None
    assert fee(oa_model=fit_score.OA_FULL)()["pay"] is None
    assert fee(oa_model=fit_score.OA_FULL, apc_usd_oa=0)()["pay"] == "no"
    assert fee(oa_model=fit_score.OA_FULL, apc_other="CHF 1,795")()["pay"] == "yes"


@pytest.mark.parametrize("cell, name", [
    ("Routledge (Taylor & Francis Group)", "Taylor & Francis"), ("Elsevier (The Lancet Group)", "Elsevier"), ("BMC, part of Springer Nature", "Springer Nature"),
    ("SAGE Publishing for the American Educational Research Association", "Sage"), ("University of Chicago Press", "University of Chicago Press"), ("", None),
])
def test_imprints_count_as_their_publisher(cell, name):
    assert venue_terms.house_of(cell) == name


def test_the_entries_give_all_three_answers():
    assert len(TERMS) > 800
    assert {t["fee"]["pay"] for t in TERMS.values()} == {"yes", "no", None}
    assert {t["ai_text"] for t in TERMS.values()} == {"banned", "limited", None}
    assert TERMS["the-review-of-economic-studies"]["fee"]["pay"] == "yes"
