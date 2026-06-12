# OpenBB Agent Research OS

An AI-agent research operating system for source-grounded market intelligence.

This package combines a local OpenBB backend, compact agent CLIs, persistent research memory, proposal-based state updates, and reusable skills. The goal is not to automate trading. The goal is to make long-running research agents reliable enough to monitor markets, verify evidence, maintain watchlists, and preserve why a thesis changed over time.

## Why This Exists

Most AI market research workflows are chat-only: a model summarizes a few headlines, gives a recommendation, and loses the reasoning trail. That breaks down when the same thesis needs to be revisited across multiple days, catalysts, filings, and market regimes.

This system treats research as an agent workflow:

1. Read structured market state.
2. Identify open research questions.
3. Verify claims against external sources.
4. Write proposed state changes.
5. Approve or reject proposals.
6. Preserve evidence, catalyst, risk, and decision history.

The result is a repeatable research loop with memory, boundaries, and auditability.

## Architecture

```text
OpenClaw heartbeat / human request
        |
        v
Agent skills and operating rules
        |
        v
Serenity agent CLI
        |
        v
OpenBB local backend + market/news data
        |
        v
Evidence store, candidate radar, catalysts, proposals
        |
        v
Human-readable briefs, scorecards, and watchlists
```

## Core Ideas

### Governed Agents

Agents can research, verify, propose, and update local state. They do not trade, send external messages, spend money, or publish conclusions without an explicit human gate.

### Evidence-First Research

Each candidate is tracked through source quality, catalyst relevance, risk flags, invalidation conditions, and confidence level. The system separates confirmed evidence from inferred, speculative, and unverified claims.

### Proposal-Based State Updates

Research updates are written as proposals before they become durable state. A proposal records the recommended change, evidence, risk, why it matters now, and the payload that would be executed.

### Persistent Memory

The system keeps durable candidate state, daily research logs, action history, and skills. This lets agents continue a thesis over multiple sessions instead of restarting from scratch.

### Tool-Oriented Workflows

The agent uses compact CLIs rather than verbose dashboards when token efficiency matters, and OpenBB Workspace when visual inspection or interactive research is useful.

## What's Included

- `backend/openbb-agent-tools`  
  OpenBB-oriented backend scripts, compact Serenity CLI, Workspace helper CLI, startup scripts, and tests.

- `skills/operate-openbb-workspace`  
  The operating skill for using the OpenBB Workspace and Serenity backend safely.

- `skills/stock-analysis`  
  A bundled third-party stock-analysis skill with scripts for ticker analysis, watchlists, portfolios, dividends, hot scans, and rumor scans. Credit: ClawHub publisher [udiedrichsen](https://clawhub.ai/user/udiedrichsen).

- `skills/serenity-methodology`  
  The reusable research methodology: evidence standards, risk and sizing guidance, candidate scorecard templates, and supplier-discovery workflows.

- `examples/serenity-state`  
  Example JSON state for candidates, evidence, catalysts, bottlenecks, and proposals.

## Agent Workflow

### 1. Start From The Radar

The radar ranks candidates by thesis quality, evidence depth, catalyst freshness, and risk flags. It is a prioritization layer, not a buy list.

For a local demo, point the backend at the included example state:

```bash
export SERENITY_DATA_DIR="$PWD/examples/serenity-state"
export PYTHONPATH="$PWD/backend/openbb-agent-tools/scripts"
```

### 2. Drill Into One Candidate

The agent reads the scorecard and evidence chain for a single symbol. It checks what is confirmed, what is inferred, and what remains unverified.

### 3. Verify A Claim

The agent verifies claims against primary or high-quality sources such as filings, company announcements, investor presentations, OpenBB data, or credible news.

### 4. Propose A Change

If the evidence changes the state of a thesis, the agent creates a proposal. Examples:

- Add confirmed evidence.
- Add a catalyst.
- Downgrade a speculative claim.
- Move a candidate from watchlist to post-rerating caution.
- Archive a candidate when the thesis is invalidated.

### 5. Approve Or Reject

Only approved proposals mutate durable state. Rejections are preserved so future agents understand why a path was not taken.

## Example Use Cases

- Premarket scan for AI infrastructure and semiconductor exposure.
- Intraday watchlist monitoring with explicit trigger levels.
- Evidence maintenance for a thesis that depends on customer qualification or revenue conversion.
- Candidate discovery around bottlenecks such as optical interconnects, advanced packaging, data-center power, liquid cooling, or nuclear infrastructure.
- Resume-ready demonstration of long-running AI agents with memory, tool use, governance, and audit trails.

## Boundary Model

The system is intentionally built with a hard separation between internal research and external action.

Allowed without external approval:

- Read market data and news.
- Search public sources.
- Write local research notes.
- Create local proposals.
- Update local evidence after verification.
- Maintain internal watchlists.

Requires explicit human approval:

- Trading or order placement.
- Paid data subscriptions.
- Public publishing.
- External messages.
- Deleting important data.
- Any irreversible or money-moving action.

## How To Present This Project

Resume phrasing:

> Built a governed AI-agent research system that combines persistent memory, tool orchestration, evidence verification, proposal-based state updates, and scheduled autonomous workflows on top of OpenBB market data.

Expanded version:

> Designed and implemented an AI Agent Research OS that turns market research into repeatable, auditable workflows. The system integrates OpenBB data, local JSON state, source verification, candidate radar, catalyst tracking, and proposal-based updates so long-running agents can monitor theses over time while respecting explicit execution boundaries.

## Tech Stack

- Python
- OpenBB
- Local JSON state stores
- Agent CLI workflows
- OpenClaw skills and heartbeat automation
- Tavily / web research
- Nasdaq and Yahoo-style market data sources
- Pytest

## Verification

The copied backend test suite passes in the local OpenBB Python environment:

```bash
SERENITY_DATA_DIR="$PWD/examples/serenity-state" \
PYTHONPATH="$PWD/backend/openbb-agent-tools/scripts" \
~/OpenBB/conda/envs/openbb/bin/python -m pytest backend/openbb-agent-tools/tests
```

Latest local result: `39 passed`.

## Notes

This repository is a packaged snapshot for portfolio and resume use. It intentionally excludes runtime logs, local caches, compiled Python files, OpenBB user data, credentials, and personal machine state.

The included example state is for demonstrating the workflow. Treat it as research memory, not investment advice.

## Credits

The bundled Stock Analysis skill is third-party work published on ClawHub by [udiedrichsen](https://clawhub.ai/user/udiedrichsen). This repository includes it as a reusable skill snapshot alongside the local OpenBB research workflow.
