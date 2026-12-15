#!/usr/bin/env python3
"""Score an RPC endpoint snapshot: USE, USE WITH FALLBACK, or SWITCH NOW.

Standard library only. No network calls: the caller measures the
endpoint (eth_chainId, eth_blockNumber, timed eth_call) and this
script only scores the JSON snapshot.
"""
import argparse
import json
import sys

REQUIRED = [
    "endpoint_name", "chain_name", "expected_chain_id", "observed_chain_id",
    "latency_ms_median", "latency_ms_p95", "success_rate_percent",
    "block_lag_blocks", "block_age_seconds", "requests_tested",
    "rate_limited", "official_docs_listed", "https",
]
OPTIONAL_BOOL = [
    "archive_support_needed", "archive_supported",
    "websocket_needed", "websocket_supported", "api_key_in_url",
]


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    return 2


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    try:
        with open(args.input, encoding="utf-8") as fh:
            snap = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return fail(f"cannot read snapshot: {exc}")
    if not isinstance(snap, dict):
        return fail("snapshot must be a JSON object")
    missing = [k for k in REQUIRED if k not in snap]
    if missing:
        return fail(f"missing required fields: {', '.join(missing)}")

    score = 100
    deductions = []
    blockers = []
    unknown = [k for k in OPTIONAL_BOOL + ["consecutive_failures"]
               if k not in snap]

    def deduct(points, reason):
        nonlocal score
        score -= points
        deductions.append({"points": points, "reason": reason})

    # Hard blockers: data from this endpoint cannot be trusted.
    if snap["observed_chain_id"] != snap["expected_chain_id"]:
        blockers.append(
            f"Chain ID mismatch: expected {snap['expected_chain_id']}, "
            f"observed {snap['observed_chain_id']} — wrong network, "
            "every read is about a different chain.")
    if snap["success_rate_percent"] < 50:
        blockers.append(
            f"Success rate {snap['success_rate_percent']}% is below 50% — "
            "most requests fail; a watch on this endpoint is blind.")
    if snap["block_age_seconds"] > 300:
        blockers.append(
            f"Latest block is {snap['block_age_seconds']}s old (>300s) — "
            "the node is stalled or far behind; balances/prices are stale.")
    if snap.get("consecutive_failures", 0) >= 10:
        blockers.append(
            f"{snap['consecutive_failures']} consecutive failures — "
            "endpoint is effectively down right now.")

    # Latency.
    med = snap["latency_ms_median"]
    if med > 2000:
        deduct(25, f"Median latency {med}ms (>2000ms) — too slow for timed claims")
    elif med > 1000:
        deduct(15, f"Median latency {med}ms (>1000ms)")
    elif med > 500:
        deduct(8, f"Median latency {med}ms (>500ms)")
    p95 = snap["latency_ms_p95"]
    if p95 > 5000:
        deduct(15, f"p95 latency {p95}ms (>5000ms) — worst calls time out watches")
    elif p95 > 2000:
        deduct(8, f"p95 latency {p95}ms (>2000ms)")

    # Reliability.
    sr = snap["success_rate_percent"]
    if 50 <= sr < 95:
        deduct(20, f"Success rate {sr}% (<95%)")
    elif 95 <= sr < 99:
        deduct(10, f"Success rate {sr}% (<99%)")
    elif 99 <= sr < 99.9:
        deduct(5, f"Success rate {sr}% (<99.9%)")
    cf = snap.get("consecutive_failures", 0)
    if 3 <= cf < 10:
        deduct(15, f"{cf} consecutive failures")
    elif 1 <= cf < 3:
        deduct(5, f"{cf} consecutive failure(s)")
    if snap["rate_limited"]:
        deduct(15, "Rate-limited (HTTP 429 / quota) during the test window")

    # Freshness.
    lag = snap["block_lag_blocks"]
    if lag > 20:
        deduct(20, f"Block lag {lag} blocks (>20) behind the chain head")
    elif lag > 5:
        deduct(10, f"Block lag {lag} blocks (>5)")
    elif lag > 2:
        deduct(5, f"Block lag {lag} blocks (>2)")
    age = snap["block_age_seconds"]
    if 120 < age <= 300:
        deduct(20, f"Latest block {age}s old (>120s)")
    elif 30 < age <= 120:
        deduct(10, f"Latest block {age}s old (>30s)")
    elif 15 < age <= 30:
        deduct(5, f"Latest block {age}s old (>15s)")

    # Fit and trust.
    if snap.get("archive_support_needed") and not snap.get("archive_supported"):
        deduct(15, "Archive state needed but not supported — old-block reads will fail")
    if snap.get("websocket_needed") and not snap.get("websocket_supported"):
        deduct(10, "WebSocket needed but not supported — no subscriptions")
    if not snap["official_docs_listed"]:
        deduct(10, "Endpoint not listed in official chain docs — provenance unverified")
    if not snap["https"]:
        deduct(15, "Plain HTTP endpoint — requests can be read/modified in transit")
    if snap.get("api_key_in_url"):
        deduct(5, "API key embedded in URL — it leaks into logs/screenshots; rotate if shared")
    tested = snap["requests_tested"]
    if tested < 10:
        deduct(10, f"Only {tested} requests tested (<10) — low confidence, re-test")
    elif tested < 30:
        deduct(5, f"Only {tested} requests tested (<30)")

    score = max(0, min(100, score))
    if blockers:
        score = min(score, 15)
        verdict = "SWITCH NOW"
    elif score >= 80:
        verdict = "USE"
    elif score >= 50:
        verdict = "USE WITH FALLBACK"
    else:
        verdict = "SWITCH NOW"

    report = {
        "endpoint_name": snap["endpoint_name"],
        "chain_name": snap["chain_name"],
        "score": score,
        "verdict": verdict,
        "hard_blockers": blockers,
        "deductions": deductions,
        "unknown_facts": unknown,
        "summary": {
            "latency_ms_median": med,
            "latency_ms_p95": p95,
            "success_rate_percent": sr,
            "block_lag_blocks": lag,
            "block_age_seconds": age,
            "requests_tested": tested,
        },
    }
    try:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    except OSError as exc:
        return fail(f"cannot write report: {exc}")

    print(f"{snap['endpoint_name']} ({snap['chain_name']}): {score}/100 — {verdict}")
    print(f"median {med}ms, p95 {p95}ms, success {sr}%, "
          f"lag {lag} block(s), head age {age}s, n={tested}")
    for blocker in blockers:
        print(f"HARD BLOCKER: {blocker}")
    for item in deductions:
        print(f"-{item['points']}: {item['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
