# ShopSmart Customer Support — Multi-Agent System

### The Problem
ShopSmart is a mid-size e-commerce platform processing **50,000** customer support tickets per day. Their current system is a simple router that classifies tickets and sends them to human agents. This approach has several limitations:

| Current Pain Point  | Impact |
|---------------------|--------|
| Human agents handle ALL tickets |	High cost, slow response times |
| No automated order lookups | Agents spend 40% of their time just looking up order status |
| No policy consistency	| Different agents give different answers about return policies |
| Platinum customers wait in the queue | VIP customers get the same treatment as everyone else |
| No conversation memory | Customers repeat themselves when they call back |



### The Solution: Multi-Agent System
A production-grade multi-agent customer support system built with **LangChain**, **LangGraph**, **MCP**, and **A2A** protocols.



### Patterns Implemented

1. **Supervisor Router** — Structured output classification with business rule overrides
2. **Specialist Sub-Agents** — Domain-specific tool-calling agents via `create_agent`
3. **Deterministic Quick-Answer** — No LLM for simple order lookups (~30-40% of tickets)
4. **RAG Policy Lookup** — FAISS semantic search across policies.md
5. **PII Redaction** — Regex (email, phone) + database (names) before LLM exposure
6. **HITL Escalation** — LangGraph `interrupt()` + `Command(resume=...)` for human review
7. **Thread Memory** — `MemorySaver` for multi-turn conversation continuity
8. **Cross-Session Store** — `InMemoryStore` for customer history across threads
9. **MCP Protocol** — MCP-first architecture: tools defined in `mcp_server.py`, accessed via `mcp_client.py`, also available standalone (`make mcp`)
10. **A2A Protocol** — Google A2A spec (Agent Cards, Task lifecycle, Registry)
11. **Dual Observability** — LangSmith auto-tracing + Langfuse callbacks



### Results & Impact
These estimates are grounded in real-world results from companies using AI support automation (e.g., Intercom, Zendesk AI, Klarna AI assistant, and IBM Watson Assistant case studies):

- **30–50%** ticket automation is typical once LLM + workflow routing is introduced.
- **25–60%** reduction in support costs via automation + deflection.
- **30–40%** of tickets are simple queries (order status, FAQs) → ideal for deterministic handling.
- **20–35%** improvement in first-response time with AI triage and prioritization.
- **15–25%** CSAT increase when memory + faster responses are introduced.
- **70%+** reduction in policy inconsistency when using centralized knowledge (RAG).


## Architecture

### Mermaid Diagram

```mermaid
graph TD
    A["🎫 Customer Ticket"] --> B["🔒 PII Redaction<br/><i>regex + database-driven</i>"]
    B --> C["🧠 Supervisor Router Node<br/><i>gpt-5-mini + Structured Output</i><br/><i>TicketClassification Pydantic model</i>"]

    C -->|"needs_escalation = true"| D["🚨 HITL Escalation Node<br/><i>interrupt() / Command(resume=...)</i>"]
    C -->|"order_status + ORD-xxxxx"| E["⚡ Quick Answer Node<br/><i>Deterministic lookup — no LLM</i>"]
    C -->|"returns"| F["📦 Returns Handler<br/><i>Returns Specialist Agent</i>"]
    C -->|"billing"| G["💳 Billing Handler<br/><i>Billing Specialist Agent</i>"]
    C -->|"product_inquiry"| H["🔍 Product Handler<br/><i>Product Specialist Agent</i>"]
    C -->|"order_status / technical"| I["📋 Order Handler<br/><i>Order Specialist Agent</i>"]

    D --> J["✉️ Response Formatter<br/><i>gpt-4.1-mini (temp=0.3)</i>"]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J

    J --> K["🔓 PII Restoration"]
    K --> L["📨 Final Customer Response"]

    subgraph MCP["MCP Protocol — 10 Tools"]
        T1["lookup_customer"]
        T2["lookup_order"]
        T3["search_orders_by_customer"]
        T4["check_return_eligibility"]
        T5["lookup_product"]
        T6["search_products"]
        T7["policy_lookup<br/><i>RAG-backed</i>"]
        T8["calculate_refund"]
        T9["check_billing_status"]
        T10["escalate_to_manager"]
    end

    subgraph RAG["RAG Knowledge Base"]
        R1["policies.md"] --> R2["RecursiveCharacterTextSplitter<br/><i>chunk_size=500, overlap=50</i>"]
        R2 --> R3["FAISS Vector Store<br/><i>text-embedding-3-small</i>"]
        R3 --> T7
    end

    subgraph MEM["Memory Layer"]
        M1["MemorySaver<br/><i>Thread-level conversation</i>"]
        M2["InMemoryStore<br/><i>Cross-session customer history</i>"]
    end

    subgraph OBS["Observability — Enabled by Default"]
        O1["LangSmith<br/><i>Auto-tracing</i>"]
        O2["Langfuse<br/><i>CallbackHandler</i>"]
        O3["Custom Scoring<br/><i>Routing accuracy</i>"]
        O4["Metrics Dashboard<br/><i>Latency, throughput, accuracy</i>"]
    end

    subgraph A2A["A2A Protocol — Google Spec"]
        A2A1["Agent Cards<br/><i>/.well-known/agent.json</i>"]
        A2A2["Task Lifecycle<br/><i>submitted → working → completed</i>"]
        A2A3["A2ARegistry<br/><i>Agent discovery</i>"]
    end

    F -.->|"A2A Task"| I
    G -.->|"A2A Task"| I

    I -.-> MCP
    F -.-> MCP
    G -.-> MCP
    H -.-> MCP
```


### LangGraph Diagram

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	supervisor(supervisor)
	quick_answer(quick_answer)
	order_handler(order_handler)
	returns_handler(returns_handler)
	billing_handler(billing_handler)
	product_handler(product_handler)
	escalation(escalation)
	format_response(format_response)
	__end__([<p>__end__</p>]):::last
	__start__ --> supervisor;
	billing_handler --> format_response;
	escalation --> format_response;
	order_handler --> format_response;
	product_handler --> format_response;
	quick_answer --> format_response;
	returns_handler --> format_response;
	supervisor -.-> billing_handler;
	supervisor -.-> escalation;
	supervisor -.-> order_handler;
	supervisor -.-> product_handler;
	supervisor -.-> quick_answer;
	supervisor -.-> returns_handler;
	format_response --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```

## Why This Architecture?
- Not every path needs AI: Simple order status queries use deterministic lookups (fast, cheap, reliable)
- Specialists outperform generalists: Each sub-agent has focused tools and prompts
- Humans stay in the loop: Critical decisions still go to human managers
- RAG ensures consistency: All agents reference the same policy knowledge base
- Single-pass routing: The supervisor classifies once and hands off — there is no return edge and no re-delegation. This is a deliberate tradeoff: it gives predictable per-ticket latency and cost, at the expense of the supervisor being able to re-route if a specialist comes up short.

### System Summary

| Component | Details |
|-----------|---------|
| **Graph Nodes** | 8 (supervisor + 4 specialist handlers + 1 deterministic path + escalation + formatter) |
| **Specialist Agents** | 4 (order, returns, billing, product) |
| **Tools** | 10 (MCP-first: defined in mcp_server.py, bridged via mcp_client.py) |
| **Primary LLM** | gpt-5-mini (supervisor + specialists) |
| **Secondary LLM** | gpt-4.1-mini (response formatter, temp=0.3) |
| **RAG** | FAISS + text-embedding-3-small (policies.md, top-3) |
| **Memory** | MemorySaver (thread) + InMemoryStore (cross-session) |
| **Protocols** | MCP (tool invocation) + A2A (inter-agent communication) |
| **Observability** | LangSmith (auto-trace) + Langfuse (callback) |
| **Frontend** | Streamlit (chat, manager review, dashboard, observability) |


### Data

| Dataset | Records | Purpose |
|---------|---------|---------|
| customers.json | 10 | Customer profiles (tier, join date, ticket history) |
| orders.json | 100 | Order catalog (status, items, tracking, delivery) |
| products.json | 20 | Product specs, pricing, stock, FAQ |
| tickets.json | 100 | Support tickets (6 categories, 4 priority levels) |
| policies.md | ~3KB | Return, shipping, billing, escalation policies (RAG source) |

### Routing Logic

```
if needs_escalation → escalation (HITL)
elif order_status + has_order_id → quick_answer (no LLM)
elif order_status (no ID) → order_handler
elif returns → returns_handler
elif billing → billing_handler
elif product_inquiry → product_handler
elif technical → order_handler
elif escalation → escalation (HITL)
else → order_handler (fallback)
```

### Escalation Triggers

- Platinum customer + high/critical priority
- Classification confidence < 0.6
- Category classified as "escalation"
- Customer explicitly requests the manager
- Legal threats or social media threats
- High-value disputes > $500


## MCP-First Tool Architecture

MCP (Model Context Protocol) is the **standard** for tool access in this project, not an add-on:

```
  mcp_server.py           mcp_client.py            agents.py
┌───────────-───┐      ┌────-─────────--─┐      ┌──────────────┐
│  FastMCP      │      │  LangChain      │      │  Specialist  │
│  10 @mcp.tool │◄─────│  StructuredTool │◄─────│  Agents      │
│  definitions  │      │  wrappers       │      │  (4 agents)  │
└──────┬─────-──┘      └──────────────---┘      └──────────────┘
       │
       ▼ (make mcp)
  External MCP Clients
  (Claude Desktop, Cursor, etc.)
```

- **`mcp_server.py`** — Single source of truth. All 10 tools are defined here with `@mcp.tool()`.
- **`mcp_client.py`** — Bridges MCP tools to LangChain `StructuredTool` objects for agent consumption.
- **`make mcp`** — Starts the MCP server standalone for external clients (stdio transport).


## Prerequisites

- **Python 3.12** (tested on 3.12.10; setup script enforces 3.12)
- **OpenAI API key** (required for LLM and embeddings)
- **LangSmith API key** (required — observability)
- **Langfuse API keys** (required — observability)

![make setup: creates .venv with Python 3.12 and installs dependencies](docs/screenshots/cli-01-make-setup.png)
*make setup: creates .venv with Python 3.12 and installs dependencies*


## Quick Start

```bash
# 1. Automated setup
make setup

# 2. Configure API keys
#    Edit .env with your OPENAI_API_KEY (required)
#    Optionally add LANGSMITH_API_KEY, LANGFUSE keys

# 3. Run smoke tests (offline — no API key needed)
make smoke

# 4. Run full test suite (requires OPENAI_API_KEY)
make test

# 5. Process a ticket via CLI
make run

# 6. Start the MCP server
make mcp

# 7. Launch the Streamlit app
make app

# 8. Generate the graph diagram (standalone)
make diagram
# Auto-generated on every make run / make app as well
# Output: docs/graph_diagram.md (Mermaid) + docs/graph_diagram.png (image)
```

![make smoke: offline smoke, PII and tool tests](docs/screenshots/cli-02-make-smoke.png)
*make smoke: offline smoke, PII and tool tests*

![make test: full suite, 48 passed](docs/screenshots/cli-03-make-test.png)
*make test: full suite, 48 passed*

![make run: one ticket processed end to end via CLI](docs/screenshots/cli-04-make-run.png)
*make run: one ticket processed end to end via CLI*

![make diagram: regenerates the graph diagram](docs/screenshots/cli-06-make-diagram.png)
*make diagram: regenerates the graph diagram*

![Auto-generated LangGraph diagram (docs/graph_diagram.png)](docs/screenshots/graph-diagram.png)
*Auto-generated LangGraph diagram (docs/graph_diagram.png)*


## Cleanup & Reinstall

To clean up build artifacts or do a full reinstall from scratch:

```bash
# Stop Streamlit first (Ctrl+C in the Streamlit terminal)

# Option 1: Clean caches only (keeps .venv)
make clean

# Option 2: Full cleanup (removes .venv for fresh reinstall)
make cleanup
```
![make clean: removes caches and build artifacts](docs/screenshots/cli-07-make-clean.png)
*make clean: removes caches and build artifacts*

After `make cleanup`, reinstall with:

```bash
make setup          # creates .venv and installs dependencies
# edit .env with your API keys (your .env file is preserved)
make smoke          # offline smoke tests
make test           # full test suite (requires OPENAI_API_KEY)
make run            # process a sample ticket via CLI
make app            # launch Streamlit frontend
```


## Project Structure

```
shopsmart-support/
├── src/shopsmart/          # Core package
│   ├── config.py           # LLM + embeddings configuration
│   ├── state.py            # State schema + Pydantic models
│   ├── data_loader.py      # JSON dataset loader
│   ├── pii.py              # PII redaction/restoration
│   ├── rag.py              # FAISS RAG from policies.md
│   ├── mcp_server.py       # FastMCP server — canonical tool definitions (10 tools)
│   ├── mcp_client.py       # MCP-to-LangChain bridge (agents consume tools via MCP)
│   ├── agents.py           # 4 specialist agent builders
│   ├── nodes.py            # All graph node functions
│   ├── a2a.py              # Google A2A protocol (full spec)
│   ├── graph.py            # StateGraph assembly + diagram generation + CLI
│   ├── observability.py    # LangSmith + Langfuse setup
│   ├── metrics.py          # System metrics tracking
│   └── charts.py           # Visualization
├── data/                   # Datasets (customers, orders, products, tickets, policies)
├── tests/                  # Test suite (smoke, tools, PII, RAG, routing, HITL, memory, MCP)
├── scripts/                # setup.sh, smoke_test.sh
├── docs/                   # Architecture diagram, auto-generated graph, metrics reference
│   └── screenshots/        # README screenshots (committed, not generated)
├── streamlit_app.py        # Streamlit web application
├── Makefile                # Build commands
└── pyproject.toml          # Dependencies
```

## Models

| Model | Role | Temperature |
|-------|------|-------------|
| gpt-5-mini | Primary (supervisor + specialists) | default |
| gpt-4.1-mini | Secondary (response formatter) | 0.3 |
| text-embedding-3-small | RAG embeddings | — |


## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | OpenAI API key |
| `LANGSMITH_API_KEY` | Yes | LangSmith auto-tracing |
| `LANGSMITH_PROJECT` | Yes | LangSmith project name (default: shopsmart-support) |
| `LANGFUSE_PUBLIC_KEY` | Yes | Langfuse callback tracing |
| `LANGFUSE_SECRET_KEY` | Yes | Langfuse secret |
| `LANGFUSE_HOST` | Yes | Langfuse host (default: https://us.cloud.langfuse.com) |


## System Metrics Reference

### Operational Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| **Routing Accuracy** | % of tickets correctly classified by supervisor | ≥ 80% |
| **Avg Latency** | Mean time from ticket submission to final response | < 5s |
| **Escalation Rate** | % of tickets requiring HITL human review | < 15% |
| **Quick Answer Rate** | % of tickets resolved via deterministic path (no LLM) | 30-40% |
| **Tool Usage** | Frequency of each tool invocation across tickets | — |
| **Category Distribution** | Breakdown of tickets by category | — |
| **Priority Distribution** | Breakdown of tickets by priority level | — |

![Dashboard: system metrics and category distribution](docs/screenshots/app-05-dashboard-metrics.png)
*Dashboard: system metrics and category distribution*

![Dashboard: latency over time and system architecture](docs/screenshots/app-06-dashboard-latency.png)
*Dashboard: latency over time and system architecture*

### Observability Metrics (LangSmith + Langfuse)

| Metric | Platform | Description |
|--------|----------|-------------|
| **Trace Latency** | Both | Per-node execution time breakdown |
| **Token Usage** | Both | Input/output tokens per LLM call |
| **Cost per Ticket** | Both | $ cost per ticket (auto-computed from tokens) |
| **Custom Scores** | Both | Routing accuracy score per classification |
| **Error Rate** | Both | Failed LLM calls or tool errors |

![Observability tab: LangSmith and Langfuse configuration](docs/screenshots/app-07-observability.png)
*Observability tab: LangSmith and Langfuse configuration*

![LangSmith project overview: trace count, latency, cost, model and tool usage](docs/screenshots/obs-01-langsmith-overview.png)
*LangSmith project overview: trace count, latency, cost, model and tool usage*

![LangSmith traces: one root trace per ticket with category and latency](docs/screenshots/obs-02-langsmith-traces.png)
*LangSmith traces: one root trace per ticket with category and latency*

![LangSmith trace detail: supervisor, returns specialist and tool calls on PII-redacted input](docs/screenshots/obs-03-langsmith-trace-detail.png)
*LangSmith trace detail: supervisor, returns specialist and tool calls on PII-redacted input*

![Langfuse home: traces, model cost and token usage](docs/screenshots/obs-04-langfuse-home.png)
*Langfuse home: traces, model cost and token usage*

![Langfuse traces list](docs/screenshots/obs-05-langfuse-traces.png)
*Langfuse traces list*

![Langfuse trace detail: web app returns ticket, node tree with per-call latency and cost](docs/screenshots/obs-06-langfuse-trace-detail.png)
*Langfuse trace detail: web app returns ticket, node tree with per-call latency and cost*


## Benchmark Baselines

Based on initial testing with a 20-ticket batch:

| Metric | Baseline |
|--------|----------|
| Routing Accuracy | ~85-95% |
| Avg Latency (quick_answer) | < 0.5s |
| Avg Latency (specialist) | 2-4s |
| Avg Latency (HITL) | Depends on human response time |
| Escalation Rate | ~10-15% (with platinum customer in dataset) |
| Quick Answer Rate | ~35% (order_status with order ID) |


### CLI Commands

```bash
make metrics    # Print system summary to stdout
make test       # Run full test suite (includes routing accuracy)
make smoke      # Quick validation (no API key required for offline tests)
```
![make metrics: system summary](docs/screenshots/cli-05-make-metrics.png)
*make metrics: system summary*


## ShopSmart Web Application (screenshots)

All README screenshots are stored in the repo under [`docs/screenshots/`](docs/screenshots/).

![Chat: order status answered by the quick-answer path](docs/screenshots/app-01-chat-order-status.png)
*Chat: order status answered by the quick-answer path*

![Chat: returns request handled by the returns specialist with RAG policy lookup](docs/screenshots/app-02-chat-returns.png)
*Chat: returns request handled by the returns specialist with RAG policy lookup*

![Chat: double charge with a legal threat escalated to a manager (HITL)](docs/screenshots/app-03-chat-escalation.png)
*Chat: double charge with a legal threat escalated to a manager (HITL)*

![Manager Review: escalation queue with approve, modify, reject](docs/screenshots/app-04-manager-review.png)
*Manager Review: escalation queue with approve, modify, reject*


## Troubleshooting

### Tests skipped with "OPENAI_API_KEY not set"

The `.env` file is not being loaded by pytest. Verify that your `.env` file exists in the project root (not `.env.example`) and contains `OPENAI_API_KEY=sk-...`. The test suite loads it automatically via `python-dotenv` in `tests/conftest.py`.

```bash
# Verify .env exists and has the key
cat .env | grep OPENAI_API_KEY
```

### OpenAI 429 "insufficient_quota" errors

Your OpenAI API key has no credits or billing is not enabled. Go to [platform.openai.com/settings/organization/billing](https://platform.openai.com/settings/organization/billing) and add a payment method or purchase credits. The full test suite costs under $0.50.



### ImportError: `create_tool_calling_agent` or `create_react_agent`

The LangChain agent API has changed across versions:
- `create_tool_calling_agent` was removed in `langchain` v1.3.10
- `create_react_agent` from `langgraph.prebuilt` is deprecated in favor of `langchain.agents.create_agent`

This project uses `create_agent` from `langchain.agents` with the `system_prompt=` parameter (not the older `prompt=` parameter). If you see `TypeError: create_agent() got an unexpected keyword argument 'prompt'`, change `prompt=` to `system_prompt=` in your agent builder calls.

The pinned versions in `pyproject.toml` are tested compatible:

```
langchain>=0.3
langchain-openai>=0.3
langgraph>=0.3
langchain-community>=0.3
```

### LangSmith 403 "Forbidden" warnings

Your `LANGSMITH_API_KEY` is invalid, expired, or associated with a different organization. Either:
- Update the key at [smith.langchain.com](https://smith.langchain.com/) → Settings → API Keys
- Or remove/comment out `LANGSMITH_API_KEY` from `.env` to disable LangSmith tracing (the system runs fine without it)

### Langfuse connection errors

Verify that both `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set in `.env`. If using Langfuse Cloud, ensure `LANGFUSE_HOST` is set to `https://us.cloud.langfuse.com` (US) or `https://cloud.langfuse.com` (EU), matching your account region.

### `langchain-community` deprecation warning

You may see: `DeprecationWarning: langchain-community is being sunset`. This is a known upstream warning — the FAISS integration still works. A future update will migrate to a standalone `langchain-faiss` package when available.

### `ModuleNotFoundError: No module named 'langchain_text_splitters'`

Run `pip install -e ".[dev]"` again — this dependency is installed transitively via `langchain`. If it persists, install directly: `pip install langchain-text-splitters`.

### macOS: Streamlit Watchdog performance warning

On macOS, Streamlit recommends the Watchdog module for better file-watching performance. This is included in the project dependencies, but requires Xcode command-line tools:

```bash
xcode-select --install   # one-time macOS setup
pip install -e ".[dev]"  # watchdog is included in dependencies
```

### Python version errors

This project requires **Python 3.12** (tested on 3.12.10). The setup script enforces this — if `python3.12` is not found, it will tell you how to install it:

```bash
brew install python@3.12     # Homebrew
pyenv install 3.12.10        # pyenv
```
![make setup: creates .venv with Python 3.12 and installs dependencies](docs/screenshots/cli-01-make-setup.png)
*make setup: creates .venv with Python 3.12 and installs dependencies*

If you see syntax errors related to `str | None` or `dict[str, list]`, your Python version is too old. Check with `python3.12 --version`.


## Author

**Marcos Oliveira** — [LinkedIn](https://www.linkedin.com/in/mfilho1/) | [GitHub](https://github.com/MAOFILHO)
