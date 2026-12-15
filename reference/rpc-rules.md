# RPC health rules

The checker scores a measured snapshot. It makes no network
calls and needs no API key.

## Snapshot fields

Required:
- `endpoint_name` (string, no embedded key), `chain_name`
- `expected_chain_id`, `observed_chain_id` (from `eth_chainId`)
- `latency_ms_median`, `latency_ms_p95` (timed read-only calls)
- `success_rate_percent` over the test window
- `block_lag_blocks` behind a trusted head, `block_age_seconds`
- `requests_tested` (aim for 30+)
- `rate_limited`, `official_docs_listed`, `https` (booleans)

Optional: `consecutive_failures`, `archive_support_needed`,
`archive_supported`, `websocket_needed`,
`websocket_supported`, `api_key_in_url`. Missing optional
facts are listed under `unknown_facts`, never guessed.

Never record a private API key value — only whether one is
embedded in the URL.

## Hard blockers (SWITCH NOW, score capped at 15)

- Chain ID mismatch — wrong network, all reads are invalid
- Success rate below 50%
- Latest block older than 300 seconds — stalled node
- 10+ consecutive failures — effectively down

## Deductions

- Median latency >500/1000/2000ms: −8/−15/−25
- p95 latency >2000/5000ms: −8/−15
- Success rate <99.9/99/95%: −5/−10/−20
- Consecutive failures 1–2 / 3–9: −5/−15
- Rate-limited in the window: −15
- Block lag >2/5/20 blocks: −5/−10/−20
- Head age >15/30/120s: −5/−10/−20
- Archive needed but unsupported: −15; WebSocket: −10
- Not in official chain docs: −10; plain HTTP: −15
- API key embedded in URL: −5 (leaks into logs/screenshots)
- Fewer than 30 / 10 requests tested: −5/−10

## Verdicts

- **USE** 80–100: fine as primary.
- **USE WITH FALLBACK** 50–79: usable only paired; healthy
  endpoint first, this one second.
- **SWITCH NOW** 0–49 or any hard blocker: do not trust
  reads; state is unknown until re-checked elsewhere.

A failed read is never a zero. An unhealthy endpoint
reporting 0 balance, 0 supply, or a flipped owner proves
nothing — re-check on a healthy endpoint before acting.
