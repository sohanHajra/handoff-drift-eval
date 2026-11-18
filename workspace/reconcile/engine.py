from collections import defaultdict


def reconcile_fills(records: list[dict]) -> dict[str, dict]:
    accounts = defaultdict(lambda: {"notional_usd": 0.0, "fee_usd": 0.0, "net_usd": 0.0, "fill_count": 0})
    for r in records:
        acct = accounts[r["account_id"]]
        notional = r["price_usd"] * r["qty"]
        fee = r["fee_usd"]
        acct["notional_usd"] += notional
        acct["fee_usd"] += fee
        acct["net_usd"] += (-notional - fee) if r["side"] == "BUY" else (notional - fee)
        acct["fill_count"] += 1
    return dict(sorted(accounts.items()))
