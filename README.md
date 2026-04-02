# RiskSentinel

**Real-time behavioral risk intelligence for Pacifica.**

RiskSentinel analyzes raw Pacifica trading activity in real time, combining behavioral signals and anomaly detection to flag suspicious account patterns early.

## What It Does

RiskSentinel is a Streamlit dashboard and risk engine built for Pacifica Testnet. It reads a Pacifica account's public trading activity and turns it into a simple, visual risk signal.

Instead of predicting prices, the project focuses on **behavioral risk**:
- trade frequency
- direction flips
- notional growth
- margin pressure
- funding events
- liquidation-related trade causes

The result is a dashboard that helps a trader, builder, or judge quickly understand whether an account looks stable, warning-level, or critical.

## Why This Matters

Perpetual trading systems can accumulate risk long before a position actually blows up. Raw account data is hard to read quickly, especially during a live demo or investigation.

RiskSentinel translates that raw activity into:
- a single risk score
- a severity label
- supporting account metrics
- trades, positions, and funding views

## Core Features

- Real-time Pacifica account inspection via REST API
- Behavioral risk scoring using heuristic signals
- Anomaly detection using `IsolationForest`
- Neon terminal-style Streamlit dashboard
- Support for inspecting **any Pacifica account address** with available activity
- Clear handling for empty accounts and invalid/unsupported addresses
- Technical data tab hidden by default, available when needed

## Project Structure

```text
app.py               Streamlit dashboard
attacker.py          Testnet activity generator / attack simulator
detector.py          Risk scoring and anomaly detection engine
pacifica_client.py   Shared Pacifica API client + signing helpers
test_connection.py   Wallet/API connection verification script
python-sdk/          Official Pacifica Python SDK clone
venv/                Local Python virtual environment
.env                 Local secrets/config (do not commit)
```

## How It Works

1. The dashboard loads a target Pacifica account.
2. The app fetches:
   - account info
   - positions
   - trade history
   - funding history
3. The detector computes behavioral features such as:
   - `trade_count`
   - `side_switches`
   - `total_notional`
   - `absolute_pnl`
   - `position_count`
   - `funding_events`
   - `liquidation_count`
   - `margin_ratio`
4. A heuristic score is combined with an `IsolationForest` anomaly signal.
5. The dashboard renders:
   - `Stable`
   - `Warning`
   - `Critical`

## Tech Stack

- Python 3.11
- Streamlit
- pandas
- scikit-learn
- requests
- python-dotenv
- solders
- base58
- Official Pacifica Python SDK

## Getting Started

### 1. Create and activate a virtual environment

```cmd
python -m venv venv
```

```cmd
D:
cd Pacifica-Hackathon
venv\Scripts\activate
```

### 2. Install dependencies

```cmd
pip install pandas streamlit scikit-learn python-dotenv requests solders base58
```

### 3. Clone the official Pacifica Python SDK

```cmd
git clone https://github.com/pacifica-fi/python-sdk.git
```

This project expects the SDK to exist locally as `python-sdk/` in the project root.

### 4. Configure your local environment

Create or edit `.env`:

```env
SOLANA_PRIVATE_KEY="your_testnet_private_key_here"
```

Important:
- use a **testnet-only** wallet
- never commit `.env`
- never use a mainnet wallet private key in this project

Note:
- the current client uses the Pacifica Testnet REST endpoint defined in code
- the private key is only required for wallet-derived flows and signed requests
- the dashboard can still inspect other active Pacifica accounts by pasted address

### 5. Verify API connectivity

```cmd
python test_connection.py
```

This checks whether the wallet can be derived correctly and whether Pacifica Testnet account endpoints respond.

## Running the Dashboard

```cmd
streamlit run app.py
```

What you get:
- account input in the sidebar
- adjustable trade/funding history window
- auto-refresh control
- risk score + severity panel
- metrics for equity, margin, positions, trades, funding, and liquidation-related signals
- overview, trades, positions, and funding tabs
- optional `Raw JSON` tab for technical inspection

## Inspecting Other Accounts

You are not limited to the wallet in `.env`.

The `Account` field in the sidebar accepts a pasted Pacifica/Solana account address. The app will query Pacifica for that address and display its activity **if the account has Pacifica data**.

If the account is valid but inactive, the dashboard shows a clear no-activity message.

## Running the Detector Directly

```cmd
python detector.py
```

Optional flags:

```cmd
python detector.py --account <ACCOUNT_ADDRESS> --trade-limit 50 --funding-limit 20
```

## Attack Simulation Script

Dry run preview:

```cmd
python attacker.py
```

Attempt live execution:

```cmd
python attacker.py --execute --bursts 2 --amount 0.001 --symbol BTC
```

## Current Status

This project is **MVP-ready** for demo and submission.

### Working
- Pacifica account reads
- dashboard rendering
- behavioral risk scoring
- anomaly score integration
- account switching by pasted address
- empty-state and invalid-address handling

### Known Limitation
- Automated order execution through `attacker.py --execute` may still be gated by Pacifica trading permissions / beta access flow.
- This does **not** block the main product: the dashboard, detector, and account monitoring flow are working.

## Demo Flow

A clean demo sequence:

1. Open the dashboard with `streamlit run app.py`
2. Show the current account's risk score and severity
3. Walk through the metrics that drive the score
4. Open `Trades`, `Positions`, and `Funding` to show supporting evidence
5. Paste another active Pacifica account into the sidebar to show multi-account inspection
6. Explain that the model scores **behavioral risk**, not price direction

## Pitch Angle

**RiskSentinel turns raw Pacifica trading activity into clear, real-time behavioral risk signals before suspicious patterns escalate.**

## Safety Notes

- Use testnet wallets only
- Do not commit `.env`
- Do not expose private keys
- Treat `attacker.py` as a testnet-only simulation tool

## Future Improvements

- Full API agent / beta-enabled automated trade flow
- richer anomaly feature set
- account risk history over time
- alert export / webhook integration
- screenshots and demo GIFs in the README
