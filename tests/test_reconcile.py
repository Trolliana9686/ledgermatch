import pandas as pd

from app.reconcile import reconcile_ledgers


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