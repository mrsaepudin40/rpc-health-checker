# RPC Health Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py)
[![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/rpc-rules.md)

Score an RPC endpoint before trusting a watch, mint, or claim to it — chain ID match, median/p95 latency, success rate, block lag and head age, rate limiting, archive/WebSocket fit, HTTPS and provenance — scored 0 to 100, with a **USE**, **USE WITH FALLBACK**, or **SWITCH NOW** verdict.

No network calls. No API key. Python 3 standard library only.

## Quick start

```bash
python3 scripts/check.py --input snapshot.json --output report.json
```

Example output:

```
flaky-public-rpc (invented) (Example Chain): 0/100 — SWITCH NOW
median 2400ms, p95 6200ms, success 42.0%, lag 48 block(s), head age 420s, n=50
HARD BLOCKER: Chain ID mismatch: expected 56, observed 97 — wrong network, every read is about a different chain.
```

## How it works

1. Probe the endpoint read-only (`eth_chainId`, `eth_blockNumber`, timed `eth_call`, at least 30 requests) and record the measurements in one JSON snapshot — see `reference/rpc-rules.md`. Never put a private API key in the snapshot.
2. Run `scripts/check.py`; it scores latency, reliability, freshness, and fit, then writes a JSON report.
3. Read the verdict before trusting reads: **USE** (80–100), **USE WITH FALLBACK** (50–79, pair it and put the healthy endpoint first), or **SWITCH NOW** (0–49, or any hard blocker).

Hard blockers — any one ends the check at SWITCH NOW:
- Chain ID mismatch (wrong network)
- Success rate below 50%
- Latest block older than 300 seconds (stalled node)
- 10 or more consecutive failures

A failed read on an unhealthy endpoint means the state is unknown — never report it as a zero balance, zero supply, or a sold item. Re-check on a healthy endpoint.

## Examples

- `examples/sample-use.json` — invented fast, official, fresh endpoint → **100/100 USE**
- `examples/sample-fallback.json` — invented slow, rate-limited endpoint → **USE WITH FALLBACK**
- `examples/sample-switch.json` — invented wrong-network, stalled endpoint → **SWITCH NOW** with hard blockers

Each has its verified `sample-report-*.json` output.

## License

MIT — see [LICENSE](LICENSE).
