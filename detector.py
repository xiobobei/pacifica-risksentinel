import argparse
import json
from statistics import mean

from sklearn.ensemble import IsolationForest

from pacifica_client import get_public_key, load_keypair, public_get


def fetch_account_snapshot(account, trade_limit=50, funding_limit=20):
    account_res = public_get("/account", {"account": account})
    positions_res = public_get("/positions", {"account": account})
    trades_res = public_get("/trades/history", {"account": account, "limit": trade_limit})
    funding_res = public_get("/funding/history", {"account": account, "limit": funding_limit})

    return {
        "account": account_res.json(),
        "positions": positions_res.json(),
        "trades": trades_res.json(),
        "funding": funding_res.json(),
    }


def safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def compute_trade_features(trades):
    trade_count = len(trades)
    notional_values = [safe_float(t.get("amount")) * safe_float(t.get("price")) for t in trades]
    pnl_values = [abs(safe_float(t.get("pnl"))) for t in trades]
    side_labels = [t.get("side", "") for t in trades]
    event_labels = [t.get("event_type", "") for t in trades]
    causes = [t.get("cause", "normal") for t in trades]

    side_switches = 0
    for prev, curr in zip(side_labels, side_labels[1:]):
        if prev != curr:
            side_switches += 1

    liquidation_count = sum(1 for cause in causes if cause and cause != "normal")
    maker_taker_mix = len(set(event_labels))

    return {
        "trade_count": trade_count,
        "total_notional": sum(notional_values),
        "mean_notional": mean(notional_values) if notional_values else 0.0,
        "max_notional": max(notional_values) if notional_values else 0.0,
        "absolute_pnl": sum(pnl_values),
        "side_switches": side_switches,
        "liquidation_count": liquidation_count,
        "maker_taker_mix": maker_taker_mix,
    }


def build_window_features(trades, window_size=5):
    if len(trades) < window_size:
        return []

    windows = []
    for index in range(0, len(trades) - window_size + 1):
        chunk = trades[index : index + window_size]
        features = compute_trade_features(chunk)
        windows.append(
            [
                features["trade_count"],
                features["total_notional"],
                features["mean_notional"],
                features["max_notional"],
                features["absolute_pnl"],
                features["side_switches"],
                features["liquidation_count"],
                features["maker_taker_mix"],
            ]
        )
    return windows


def compute_ml_anomaly_score(trades):
    windows = build_window_features(trades)
    if len(windows) < 4:
        return None

    model = IsolationForest(contamination=0.25, random_state=42)
    model.fit(windows)
    latest_window = [windows[-1]]
    decision = model.decision_function(latest_window)[0]
    prediction = model.predict(latest_window)[0]

    if prediction == -1:
        return min(100.0, 70.0 + abs(decision) * 100.0)
    return max(0.0, 50.0 - decision * 50.0)


def compute_risk_score(snapshot):
    account_data = snapshot["account"].get("data") or {}
    positions = snapshot["positions"].get("data") or []
    trades = snapshot["trades"].get("data") or []
    funding = snapshot["funding"].get("data") or []

    trade_features = compute_trade_features(trades)
    equity = safe_float(account_data.get("account_equity"))
    margin_used = safe_float(account_data.get("total_margin_used"))
    margin_ratio = (margin_used / equity) if equity > 0 else 0.0
    funding_events = len(funding)
    position_count = len(positions)

    heuristic_score = 0.0
    heuristic_score += min(25.0, trade_features["trade_count"] * 3.0)
    heuristic_score += min(20.0, trade_features["side_switches"] * 4.0)
    heuristic_score += min(20.0, trade_features["absolute_pnl"] / 5.0)
    heuristic_score += min(15.0, trade_features["total_notional"] / 500.0)
    heuristic_score += min(10.0, position_count * 5.0)
    heuristic_score += min(10.0, funding_events * 2.0)
    heuristic_score += min(30.0, trade_features["liquidation_count"] * 15.0)
    heuristic_score += min(20.0, margin_ratio * 100.0)
    heuristic_score = min(100.0, heuristic_score)

    ml_score = compute_ml_anomaly_score(trades)
    final_score = heuristic_score if ml_score is None else round(0.65 * heuristic_score + 0.35 * ml_score, 2)

    return {
        "account": snapshot["account"].get("data") or {},
        "features": {
            **trade_features,
            "position_count": position_count,
            "funding_events": funding_events,
            "margin_ratio": round(margin_ratio, 6),
        },
        "heuristic_score": round(heuristic_score, 2),
        "ml_score": None if ml_score is None else round(ml_score, 2),
        "risk_score": round(final_score, 2),
        "severity": severity_label(final_score),
    }


def severity_label(score):
    if score >= 75:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def main():
    parser = argparse.ArgumentParser(
        description="Fetch Pacifica account data and compute a lightweight anomaly risk score."
    )
    parser.add_argument(
        "--account",
        default=None,
        help="Optional account address. Default: derive from SOLANA_PRIVATE_KEY",
    )
    parser.add_argument(
        "--trade-limit",
        type=int,
        default=50,
        help="Trade history rows to fetch, default 50",
    )
    parser.add_argument(
        "--funding-limit",
        type=int,
        default=20,
        help="Funding history rows to fetch, default 20",
    )
    args = parser.parse_args()

    account = args.account
    if account is None:
        keypair = load_keypair()
        account = get_public_key(keypair)

    snapshot = fetch_account_snapshot(
        account=account,
        trade_limit=args.trade_limit,
        funding_limit=args.funding_limit,
    )
    result = compute_risk_score(snapshot)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
