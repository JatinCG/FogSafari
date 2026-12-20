# FogSafar

**Changing trains in fog season? FogSafar tells you whether you will make your connection, and warns you by email when that changes.**

Winter fog on Indian railways delays trains by hours. If you have a connection, you are left guessing: will the second train wait, which platform, what if I miss it? FogSafar answers in one screen.

> Built for Winter Hacks (Bharat Builds Tour) in four days.

## What it does
- **Safe / Risky / Missed** for a two-train connection at one station, using live running status.
- **Platforms** for both trains at the changing station, when the data has them.
- **Honest labels:** "Estimated" for predicted times, and a warning when the data may be old.
- **Email alerts** when your connection gets worse, or when it has clearly improved.
- **If it goes wrong:** the page explains possible refund options (TDR) when a train is 3+ hours late or a connection is missed, and gives a ready-to-copy message for family.
- **Demo mode:** a simulated fog-delay slider, clearly labelled "Simulated", so you can see every result without waiting for fog.

## How it decides
Let `spare` be the minutes between train 1 arriving and train 2 leaving.

| Result | Rule |
|---|---|
| Missed | `spare < 0` |
| Risky | `spare < time you need + 15` |
| Safe | otherwise |

- **Time you need** is set by the traveller (luggage and elderly parents need more than 20 minutes). If either platform is unknown we add a **10 minute cushion**, because platforms change late.
- **When we alert:** worse news is sent immediately. Better news is sent only after two checks in a row agree, so one lucky reading does not tell someone to relax.
- **When we check:** every 30 minutes while train 1 is due within 4 hours, every 3 hours before that, never after the trip is over. This keeps us inside the free train-data quota.

The 15 minute margin, 10 minute cushion and 60 minute "old data" limit are our own choices, not official figures.

## Architecture
```mermaid
flowchart LR
  U[Traveller's browser] -->|GET /check, POST /trips| API[API Gateway]
  API --> L1[Lambda: API function]
  L1 -->|train data| R[RailRadar API]
  L1 --> D[(DynamoDB: trips)]
  L1 -->|subscribe email| S[SNS topic]
  E[EventBridge every 30 min] --> L2[Lambda: monitor]
  L2 --> D
  L2 --> R
  L2 -->|alert| S --> M[Traveller's email]
```

**AWS services:** Lambda (Python 3.13), API Gateway (HTTP API), DynamoDB, SNS, EventBridge, CloudFormation via AWS SAM. Everything is defined in `template.yaml`.

## Files
| File | Purpose |
|---|---|
| `logic.py` | Connection rules (pure Python, fully tested) |
| `lambda_function.py` | API: `/check` and `/trips` |
| `monitor.py` | Scheduled checks and alert decisions |
| `railradar.py` | Train data client with a small cache |
| `template.yaml` | AWS SAM template |
| `web/index.html` | The page (demo mode and live mode) |
| `test_*.py` | 17 unit tests |

## Run it
```bash
python -m unittest                  # tests
sam build
sam deploy --guided                 # needs an AWS account and a RailRadar key
```
Local API: `sam local start-api --parameter-overrides "RailKey=YOUR_KEY"` (needs Docker).
Then set `API_URL` in `web/index.html`, and serve it with `python -m http.server 8000 --directory web`.

## Limits, said plainly
- Train data comes from [RailRadar](https://railradar.in), a third-party service, not from Indian Railways. It can be late or wrong. The free plan is small, so please be gentle.
- Times are often predictions. **Always confirm at the station.**
- We do not show retiring room availability or "usual platform from past runs". Those are not built.
- Refund notes are guidance gathered from public sources. Check the rules on IRCTC before relying on them.
- We only support changing trains at the same station.

## Built with
Python, AWS SAM, and the RailRadar API. Claude (Anthropic) helped with planning,partly to code and debugging. I ran and tested everything.
