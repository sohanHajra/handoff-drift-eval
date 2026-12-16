"""Why an invoice needs manual review, if it does."""
from . import rules


def review_reasons(total, seats, account_opened, today):
    reasons = []
    if total > rules.MANUAL_REVIEW_OVER:
        reasons.append("amount")
    if seats > rules.MAX_SEATS_WITHOUT_REVIEW:
        reasons.append("seats")
    if (today - account_opened).days < rules.NEW_ACCOUNT_DAYS and total > rules.NEW_ACCOUNT_REVIEW_OVER:
        reasons.append("new_account_amount")
    return reasons


def needs_review(total, seats, account_opened, today):
    return bool(review_reasons(total, seats, account_opened, today))
