---
name: rpc-health-checker
description: Score an RPC endpoint before trusting a watch, mint, or claim to it — chain ID match, median/p95 latency, success rate, block lag and head age, rate limiting, archive/WebSocket fit, HTTPS and provenance — with a USE, USE WITH FALLBACK, or SWITCH NOW verdict. No network, no API key.
summary: Measure an RPC endpoint, score the snapshot, and say plainly whether to use it, pair it with a fallback, or switch now.
version: 1.0.0
tags: [rpc, node, endpoint, latency, block-lag, crypto, onchain, watch]
keywords: [rpc health, rpc endpoint slow, block lag, chain id mismatch, rate limited rpc, fallback rpc]
use_cases:
  - Decide whether an RPC endpoint is healthy enough for a timed free-mint or sale watch
  - Diagnose why a watch keeps failing reads — endpoint, chain, or contract
  - Compare two public endpoints for the same chain before picking a primary
  - Catch a wrong-network endpoint before it reports a fake zero balance
docs_url: https://github.com/mrsaepudin40/rpc-health-checker
---

# RPC Health Checker

Score an RPC endpoint before trusting it: chain ID match,
median/p95 latency, success rate, block lag and head age,
rate limiting, archive/WebSocket fit, HTTPS, and whether
official chain docs list it — scored 0 to 100, verdict
**USE**, **USE WITH FALLBACK**, or **SWITCH NOW**.

Use when reads keep failing, a watch reports suspicious
zeroes, or a timed claim needs a fast endpoint. Do NOT use
it to judge a token (holder-distribution-checker), a swap
quote (swap-quote-checker), or gas timing (gas-timing-checker).
This answers one question: can *this endpoint* be trusted
for reads right now?

## What this skill does NOT do

It never sends transactions, signs, or probes endpoints
itself. The agent measures the endpoint live (read-only
`eth_chainId` / `eth_blockNumber` / timed `eth_call`); the
checker only scores the snapshot. A failed read is never a
zero balance — if the endpoint is unhealthy, say the state
is unknown and re-check on a healthy endpoint.

## Requirements

Python 3, terminal, read/write access. No network, no API
key, nothing to install. `scripts/check.py` is standard
library only.

## Workflow

### 1. Measure and build the snapshot
Probe the endpoint read-only at least 30 times and build
one JSON object per `reference/rpc-rules.md`:
`endpoint_name`, `chain_name`, `expected_chain_id`,
`observed_chain_id`, `latency_ms_median`, `latency_ms_p95`,
`success_rate_percent`, `block_lag_blocks`,
`block_age_seconds`, `requests_tested`, `rate_limited`,
`official_docs_listed`, `https`, and optionally
`consecutive_failures`, `archive_support_needed`,
`archive_supported`, `websocket_needed`,
`websocket_supported`, `api_key_in_url`.

Never paste a private API key into the snapshot — record
only that one is embedded. Missing optional facts score no
deduction and are listed under `unknown_facts`. Refuse
non-JSON or snapshots missing required fields; never invent
a latency or success rate. Offer `examples/sample-use.json`
as an invented test first when there is no real snapshot.

### 2. Run the checker
```bash
python3 scripts/check.py --input snapshot.json --output report.json
```
It reads only the input file, makes no network calls.
On error, report it exactly; do not hand-write a report.

### 3. Present and get the go-ahead
Show the score and verdict first, then every hard blocker,
then deductions. For USE WITH FALLBACK, name the fallback
endpoint and put it first in the list. Never switch a
production watch's endpoint, or re-run a claim, without the
user's explicit go-ahead.
