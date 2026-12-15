import pandas as pd

from app.reconcile import reconcile_ledgers, amount_within_tolerance


def make_df(rows):
    return pd.DataFrame(rows, columns=["date", "amount", "description"])


def test_exact_match():
    internal = make_df([
        {"date": "2026-03-01", "amount": 100.00, "description": "Vendor Payment"}
    ])
    bank = make_df([
        {"date": "2026-03-01", "amount": 100.00, "description": "Vendor Payment"}
    ])

    result = reconcile_ledgers(internal, bank)

    assert result["summary"]["matched_count"] == 1
    assert result["matched_transactions"][0]["match_type"] == "strong_match"
    assert result["matched_transactions"][0]["confidence_score"] == 1.0


def test_unmatched_transactions():
    internal = make_df([
        {"date": "2026-03-01", "amount": 75.00, "description": "Coffee"}
    ])
    bank = make_df([
        {"date": "2026-03-05", "amount": 90.00, "description": "Office Supplies"}
    ])

    result = reconcile_ledgers(internal, bank)

    assert result["summary"]["matched_count"] == 0
    assert result["summary"]["unmatched_internal_count"] == 1
    assert result["summary"]["unmatched_bank_count"] == 1


def test_bank_transaction_not_reused():
    internal = make_df([
        {"date": "2026-03-01", "amount": 100.00, "description": "Payment"},
        {"date": "2026-03-01", "amount": 100.00, "description": "Payment"},
    ])
    bank = make_df([
        {"date": "2026-03-01", "amount": 100.00, "description": "Payment"}
    ])

    result = reconcile_ledgers(internal, bank)

    assert result["summary"]["matched_count"] == 1
    assert result["summary"]["unmatched_internal_count"] == 1
    from app.reconcile import amount_within_tolerance


def test_amount_tolerance_boundary():
    assert amount_within_tolerance("100.00", "100.01", "0.01")
    assert not amount_within_tolerance("100.00", "100.02", "0.01")


def test_amount_rejects_invalid_values():
    assert not amount_within_tolerance("invalid", "100.00")
    assert not amount_within_tolerance("NaN", "100.00")

def test_ambiguous_match_requires_review():
    internal = make_df([
        {
            "date": "2026-03-01",
            "amount": 100.00,
            "description": "Vendor Payment",
        }
    ])

    bank = make_df([
        {
            "date": "2026-03-01",
            "amount": 100.00,
            "description": "Vendor Payment A",
        },
        {
            "date": "2026-03-01",
            "amount": 100.00,
            "description": "Vendor Payment B",
        },
    ])

    result = reconcile_ledgers(internal, bank)

    assert result["summary"]["ambiguous_count"] == 1
    assert len(result["ambiguous_matches"]) == 1
    assert result["summary"]["matched_count"] == 0