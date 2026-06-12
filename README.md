# ⚡ Synapse Protocol

> A GenLayer Intelligent Contract that provides AI Reasoning-as-a-Service for any blockchain — submit any data payload and receive a multi-node consensus-verified AI analysis stored permanently on-chain.

[![GenLayer Studio](https://img.shields.io/badge/GenLayer_Studio-Open_Contract-7c3aed?style=for-the-badge&logoColor=white)](https://studio.genlayer.com/?import-contract=0x059FA132Eb972ab0268350AF2aD010DE6ba9b25e)
[![Network](https://img.shields.io/badge/Network-GenLayer_Studionet-06b6d4?style=for-the-badge)](https://studio.genlayer.com)
[![License](https://img.shields.io/badge/License-MIT-10b981?style=for-the-badge)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Live Deployment](#-live-deployment)
- [How It Works](#-how-it-works)
- [Contract Architecture](#-contract-architecture)
- [Methods](#-methods)
- [Frontend](#-frontend)
- [Getting Started](#-getting-started)
- [Example Inputs](#-example-inputs)
- [Project Structure](#-project-structure)
- [Tech Stack](#-tech-stack)

---

## 🌐 Overview

**Synapse Protocol** is a GenLayer Intelligent Contract that acts as a decentralized AI coprocessor — any external chain, dApp, or protocol can submit a data payload through the gateway and receive a trustless, consensus-backed AI reasoning result stored permanently on-chain.

Instead of relying on centralized AI APIs or trusted third-party oracles, Synapse routes every request through five independent validator nodes. Each node runs the same LLM analysis independently. Only when all nodes agree on the result does GenLayer's `strict_eq` consensus engine commit it to state.

**Use cases:**
- **Sentiment analysis** — analyze market news, social data, or community signals
- **Risk assessment** — evaluate DeFi protocol or wallet risk profiles
- **Fraud detection** — scan transaction patterns or contract behavior
- **Contract auditing** — automated preliminary security review
- **Price prediction** — trend analysis from on-chain or off-chain data
- **Custom reasoning** — any structured or unstructured data payload

---

## 🚀 Live Deployment

| Resource | Link |
|---|---|
| **Contract on GenLayer Studio** | [0x059FA132Eb972ab0268350AF2aD010DE6ba9b25e](https://studio.genlayer.com/?import-contract=0x059FA132Eb972ab0268350AF2aD010DE6ba9b25e) |
| **Network** | GenLayer Studionet |
| **Contract Address** | `0x059FA132Eb972ab0268350AF2aD010DE6ba9b25e` |

---

## ⚙️ How It Works

```
External chain / dApp
        │
        │  submit via gateway address
        ▼
request_ai_reasoning(request_id, origin_chain, requester, task_type, input_data)
        │
        ├── Gateway authorization check (deterministic)
        ├── Duplicate request_id check (deterministic)
        ├── Store PENDING record in state["req:{id}"]
        │
        └── run_evaluation() inner function
                │
                ├── gl.nondet.exec_prompt()
                │   5 validator nodes independently run LLM
                │   against the task_type + input_data payload
                │
                └── gl.eq_principle.strict_eq()
                    All 5 nodes must return identical JSON
                            │
                    ┌───────┴────────┐
                 AGREE            DISAGREE
                    │                │
              state committed    tx rejected
              status=COMPLETED   resubmit needed
              confidence_score
              ai_response
                    │
        get_verified_response(request_id)
        → returns full result + consensus proof
```

### Gateway Pattern

The contract uses a **gateway authorization pattern** — only the registered gateway address can submit AI reasoning requests. This allows:

- A single trusted relayer or cross-chain bridge to batch requests
- The owner to rotate the gateway via `set_gateway()` without redeploying
- Future integration with cross-chain messaging protocols (LayerZero, Wormhole, etc.)

---

## 🏗️ Contract Architecture

```python
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

class SynapseCoprocessor(gl.Contract):
    state: TreeMap[str, str]   # Single TreeMap, prefixed key namespacing
```

### Storage Design

All state lives in a single `TreeMap[str, str]` — required because GenLayer's storage engine only supports one `TreeMap` initialization per contract:

| Key | Value | Description |
|---|---|---|
| `"owner"` | `"0xOwner…"` | Contract deployer — can call `set_gateway()` |
| `"gateway"` | `"0xGateway…"` | Only address authorized to submit requests |
| `"req:{id}"` | JSON string | Full request + response record |

### Request Record Schema

```json
{
  "origin_chain":      "Ethereum",
  "requester_address": "0x1234…",
  "task_type":         "sentiment_analysis",
  "input_data":        "Raw payload text…",
  "status":            "COMPLETED",
  "ai_response":       "Sentiment analysis complete. Positive signals…",
  "confidence_score":  85
}
```

---

## 📌 Methods

### Write Methods

#### `request_ai_reasoning(request_id, origin_chain, requester_address, task_type, input_data) → bool`

Core oracle method. Accepts a reasoning request, runs 5-node LLM consensus, stores result.

```python
request_id:        str   # Unique ID for this request (e.g. "req-001")
origin_chain:      str   # Source chain (e.g. "Ethereum", "Base", "Arbitrum")
requester_address: str   # Caller's address on the origin chain
task_type:         str   # Analysis type (see supported types below)
input_data:        str   # Raw data payload to analyze
```

**Supported task types:**

| Task Type | Description |
|---|---|
| `sentiment_analysis` | Bullish/bearish signals from text or market data |
| `risk_assessment` | Risk profile scoring for protocols or wallets |
| `fraud_detection` | Anomaly and fraud pattern detection |
| `price_prediction` | Trend direction analysis |
| `contract_audit` | Preliminary security review |
| `custom` | Any freeform reasoning task |

**Authorization:** Only the registered `gateway` address can call this method.

**Returns:** `True` on success. State is updated with `status = "COMPLETED"` or `"FAILED"`.

#### `set_gateway(new_gateway) → bool`

Updates the authorized gateway address. Only callable by the contract owner.

```python
new_gateway: str   # New gateway address
```

### View Methods

#### `get_verified_response(request_id) → str`

Returns the full AI reasoning result as a JSON string, including consensus proof metadata.

```json
{
  "request_id":       "req-001",
  "origin_chain":     "Ethereum",
  "status":           "COMPLETED",
  "ai_response":      "Sentiment analysis complete…",
  "confidence_score": 85,
  "proof_type":       "GenLayer Optimistic Consensus Proof"
}
```

Returns `{"status": "NOT_FOUND"}` if the ID does not exist.

#### `get_request_status(request_id) → str`

Returns just the status string: `PENDING` | `COMPLETED` | `FAILED` | `NOT_FOUND`.

#### `get_owner() → str`

Returns the contract owner address.

#### `get_gateway() → str`

Returns the current authorized gateway address.

---

## 🖥️ Frontend

A deep-space purple/violet single-page dashboard with animated orb background:

- **Hero section** — contract address, network info, animated gradient title
- **Stats row** — total requests, completed, failed, average confidence
- **Request AI Reasoning panel** — task type pill selector (Sentiment, Risk, Fraud, Price, Audit, Custom), 5-node consensus animation in terminal, response card with confidence bar
- **Set Gateway panel** — `set_gateway()` with owner validation
- **Query panel** — `get_verified_response()` and `get_request_status()` side by side
- **Request Registry table** — all requests with chain badge, task type, status pill, confidence score, and query shortcut
- **Transaction log** — every call with status indicators

### Running locally

```bash
open frontend/index.html

# or serve with any static server
npx serve frontend/
python3 -m http.server 8080 --directory frontend/
```

### Deploying

```bash
# Netlify
netlify deploy --prod --dir frontend/

# Vercel
vercel --prod
```

---

## 🏁 Getting Started

### 1. Open in GenLayer Studio

```
https://studio.genlayer.com/?import-contract=0x059FA132Eb972ab0268350AF2aD010DE6ba9b25e
```

### 2. Submit a Sentiment Analysis Request

```
request_id:        req-001
origin_chain:      Ethereum
requester_address: 0xYourAddress
task_type:         sentiment_analysis
input_data:        Uniswap V4 announced new hook architecture. Community sentiment
                   is mixed — developers excited, LPs cautious. Volume up 34%.
```

**Expected:** `status = COMPLETED`, confidence ≥ 70, AI reasoning stored on-chain.

### 3. Submit a Risk Assessment

```
request_id:        req-002
origin_chain:      Base
requester_address: 0xYourAddress
task_type:         risk_assessment
input_data:        Protocol TVL dropped 40% in 48 hours. Three large withdrawals
                   from single address. No announcement from team.
```

### 4. Query the Result

```
get_verified_response("req-001")
```

Returns the full JSON record with AI response, confidence score, and consensus proof type.

### 5. Rotate the Gateway

```
set_gateway("0xNewGatewayAddress")
```

Only callable from the owner address. Allows rotating the gateway without redeployment.

---

## 📁 Project Structure

```
synapse-protocol/
├── contract/
│   └── synapse_coprocessor.py     # GenLayer Intelligent Contract
├── frontend/
│   └── index.html                 # Single-file dashboard
├── docs/
│   └── architecture.md            # Deep-dive architecture notes
├── .gitignore
├── LICENSE
├── package.json
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Blockchain** | GenLayer (L2, Studionet) |
| **Contract Language** | Python (GenLayer Intelligent Contract) |
| **AI Consensus** | `gl.eq_principle.strict_eq` — 5 validator nodes |
| **LLM Execution** | `gl.nondet.exec_prompt` (multi-model via OpenRouter) |
| **Storage** | `TreeMap[str, str]` with prefixed key namespacing |
| **Gateway Pattern** | Owner-controlled authorized submitter address |
| **Frontend** | Vanilla HTML / CSS / JS — zero dependencies |
| **Fonts** | Space Grotesk · Space Mono (Google Fonts) |

---

## 📜 License

MIT — see [LICENSE](LICENSE) for details.
