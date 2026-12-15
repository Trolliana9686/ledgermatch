
from datetime import datetime
from decimal import Decimal, InvalidOperation

from Levenshtein import ratio

# Financial amount comparisons

def parse_date(value):
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def amount_within_tolerance(amount1, amount2, tolerance=0.01):
    try:
        a = Decimal(str(amount1))
        b = Decimal(str(amount2))
        tol = Decimal(str(tolerance))

        if not all(x.is_finite() for x in (a, b, tol)):
            return False

        if tol < 0:
            return False

        return abs(a - b) <= tol

    except (InvalidOperation, ValueError, TypeError):
        return False


def date_within_tolerance(date1, date2, tolerance_days=1):
    d1 = parse_date(date1)
    d2 = parse_date(date2)

    return abs((d1 - d2).days) <= tolerance_days

# Match classification

def classify_match(row1, row2, amount_match, date_match, desc_score):
    if amount_match and date_match and desc_score >= 0.90:
        return "strong_match"

    if amount_match and date_match:
        return "probable_match"

    if amount_match and not date_match:
        return "date_mismatch"

    if date_match and not amount_match:
        return "amount_mismatch"

    return "weak_match"

# Reconciliation engine

def reconcile_ledgers(
    df1,
    df2,
    amount_tolerance=0.01,
    date_tolerance_days=1,
):
    matches = []
    unmatched_internal = []
    unmatched_bank = []
    ambiguous_matches = []

    ambiguity_margin = 0.02
    match_threshold = 0.70

    # Each bank transaction can only be matched once
    used_bank_rows = set()

    for i, row1 in df1.iterrows():
        best_match = None
        best_score = 0
        best_classification = None

        candidates = []

        for j, row2 in df2.iterrows():

            if j in used_bank_rows:
                continue

            # Compare financial amounts
            amount_match = amount_within_tolerance(
                row1["amount"],
                row2["amount"],
                amount_tolerance,
            )

            # Compare transaction dates
            date_match = date_within_tolerance(
                row1["date"],
                row2["date"],
                date_tolerance_days,
            )

            # Compare transaction descriptions
            desc_score = ratio(
                str(row1["description"]).lower(),
                str(row2["description"]).lower(),
            )

            # Weighted reconciliation score
            total_score = (
                (0.45 if amount_match else 0)
                + (0.35 if date_match else 0)
                + (0.20 * desc_score)
            )

            classification = classify_match(
                row1,
                row2,
                amount_match,
                date_match,
                desc_score,
            )

            # Record all plausible candidates
            if total_score >= match_threshold:
                candidates.append({
                    "bank_index": j,
                    "score": total_score,
                    "classification": classification,
                })

            # Track highest-scoring candidate
            if total_score > best_score:
                best_score = total_score
                best_match = j
                best_classification = classification

        # Ambiguity detection

        candidates.sort(
            key=lambda candidate: candidate["score"],
            reverse=True,
        )

        if len(candidates) >= 2:
            first = candidates[0]
            second = candidates[1]

            score_difference = first["score"] - second["score"]

            if score_difference <= ambiguity_margin:
                ambiguous_matches.append({
                    "internal_transaction": row1.to_dict(),
                    "candidate_bank_indices": [
                        first["bank_index"],
                        second["bank_index"],
                    ],
                    "scores": [
                        round(first["score"], 2),
                        round(second["score"], 2),
                    ],
                    "status": "requires_review",
                })

                unmatched_internal.append(row1.to_dict())
                continue

        # Confirm best available match

        if best_match is not None and best_score >= match_threshold:

            used_bank_rows.add(best_match)

            bank_row = df2.loc[best_match]

            matches.append({
                "internal_description": row1["description"],
                "bank_description": bank_row["description"],
                "internal_date": row1["date"],
                "bank_date": bank_row["date"],
                "internal_amount": float(row1["amount"]),
                "bank_amount": float(bank_row["amount"]),
                "confidence_score": round(best_score, 2),
                "match_type": best_classification,
            })

        else:
            unmatched_internal.append(row1.to_dict())

    # Identify unmatched bank transactions

    for j, row2 in df2.iterrows():
        if j not in used_bank_rows:
            unmatched_bank.append(row2.to_dict())

    # Return reconciliation report

    return {
        "summary": {
            "internal_transaction_count": len(df1),
            "bank_transaction_count": len(df2),
            "matched_count": len(matches),
            "ambiguous_count": len(ambiguous_matches),
            "unmatched_internal_count": len(unmatched_internal),
            "unmatched_bank_count": len(unmatched_bank),
            "match_rate": round(
                len(matches) / max(len(df1), 1),
                2,
            ),
        },
        "matched_transactions": matches,
        "ambiguous_matches": ambiguous_matches,
        "unmatched_internal": unmatched_internal,
        "unmatched_bank": unmatched_bank,
    }
