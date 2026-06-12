# Agent OpenBB Tools

This folder contains project-specific research scripts that run on the canonical local OpenBB installation.

The intended user experience is workspace-first: the human stays in OpenBB Workspace, while an agent uses compact CLIs to research, queue structured proposals, and operate dashboard widgets through the Workspace MCP Companion.

## Current operating model

Last verified: 2026-06-03.

- OpenBB API backend: `http://127.0.0.1:6900`
- Workspace MCP Companion: `http://127.0.0.1:8787/mcp`
- Optional OpenBB data MCP: `http://127.0.0.1:8790/mcp`
- Workspace backend: `OpenBB Agent Serenity`
- Workspace backend ID: `BACKEND_ID`
- Main dashboard: `Serenity Agent Ops`
- Main dashboard ID: `DASHBOARD_ID`
- Live backend widget count: `423`

The dashboard flow is:

1. `Daily Brief` shows pending proposals plus current action items.
2. `Radar`, `Scorecard`, and `Evidence` explain why a name is worth attention.
3. The agent checks external evidence before treating a thesis as completed research.
4. The agent writes research conclusions as structured proposals, not chat-only text.
5. `Agent Proposals` shows pending agent recommendations.
6. `Approve Proposal` executes the proposal payload.
7. `Reject Proposal` closes the proposal without writing research data.
8. `Proposal History` preserves executed and rejected decisions.

Local Serenity data is not a complete research source. It is a queue, memory layer, scoring context, and approval system. A real one-stop research run must add fresh external inputs such as official OpenBB widgets, optional OpenBB data MCP, filings, transcripts, press releases, investor presentations, customer announcements, credible supply-chain sources, or web research when current facts are needed.

## Daily startup

Start the OpenBB API backend:

```bash
./backend/openbb-agent-tools/start-openbb-api.sh
```

In OpenBB Workspace, connect or confirm the Workspace MCP Companion sidecar:

```text
http://127.0.0.1:8787
http://127.0.0.1:8787/mcp
```

Then refresh the Workspace backend:

```bash
./backend/openbb-agent-tools/workspace-agent refresh-backend BACKEND_ID
```

Quick checks:

```bash
./backend/openbb-agent-tools/serenity-agent daily-brief --limit 8
./backend/openbb-agent-tools/serenity-agent proposals
./backend/openbb-agent-tools/workspace-agent health
./backend/openbb-agent-tools/workspace-agent read-dashboard DASHBOARD_ID
```

## Agent one-stop workflow

Agents should load this skill before working with the dashboard:

```text
~/.agents/skills/operate-openbb-workspace/SKILL.md
```

For routine research, use the compact CLIs instead of listing MCP tools:

1. Read the queue:

```bash
./backend/openbb-agent-tools/serenity-agent daily-brief --limit 8
```

2. Drill into the selected symbol:

```bash
./backend/openbb-agent-tools/serenity-agent scorecard DEMO1
./backend/openbb-agent-tools/serenity-agent evidence DEMO1 --limit 10
```

3. Run an external evidence pass. Use Workspace/OpenBB data first, then primary company sources or web research when the claim depends on current or thesis-critical facts.

Every external evidence item that affects the recommendation should preserve source type, source name, date, URL when available, exact claim, evidence level, and invalidation condition.

4. Create a pending proposal:

```bash
./backend/openbb-agent-tools/serenity-agent propose-evidence DEMO1 \
  --level inferred \
  --source-type filing \
  --source "company update" \
  --date 2026-06-03 \
  --claim "Customer qualification evidence needs verification before promotion." \
  --risk "Still not primary-source confirmed." \
  --why-now "Action Inbox contains unverified DEMO1 evidence."
```

5. Present the proposal queue:

```bash
./backend/openbb-agent-tools/serenity-agent proposals
```

6. Stop unless the user explicitly approves. Approval is the real write:

```bash
./backend/openbb-agent-tools/serenity-agent approve prop_...
./backend/openbb-agent-tools/serenity-agent reject prop_... --reason "Not enough primary-source support."
```

If the dashboard is missing proposal widgets:

```bash
./backend/openbb-agent-tools/workspace-agent add-proposal-layer DASHBOARD_ID
```

If the dashboard is missing official OpenBB evidence widgets:

```bash
./backend/openbb-agent-tools/workspace-agent add-external-evidence-layer DASHBOARD_ID --symbol DEMO1
```

## Canonical environment

Use the existing OpenBB Python environment:

```bash
~/OpenBB/conda/envs/openbb/bin/python
```

Verified environment:

- Python 3.13.11
- OpenBB 4.6.0
- OpenBB API backend configured in `~/OpenBB/backends/backends.json`
- Optional OpenBB data MCP backend configured in `~/OpenBB/backends/backends.json`

## Scripts

### Smoke test

```bash
~/OpenBB/conda/envs/openbb/bin/python ./backend/openbb-agent-tools/scripts/smoke_test.py
```

## Directory roles

- `~/OpenBB/` - canonical OpenBB installation, backends, and project-specific scripts.
- `<OpenBB user data directory>/` - OpenBB user data/logs.
- `<OpenBB platform config directory>/` - OpenBB platform settings and credentials. Do not print or commit secrets.
- `./reports/` - generated research snapshots.

## Workspace MCP and optional data MCP

Port ownership:

- `6900` / `6901` - OpenBB API backend for Workspace widgets and the Serenity CLI. The CLI auto-detects both.
- `8787` - official OpenBB Workspace MCP sidecar for browser/UI control.
- `8790` - optional OpenBB data MCP for direct data-tool access. Prefer the Serenity CLI for agent research workflows.

Start the official Workspace MCP sidecar:

```bash
./backend/openbb-agent-tools/start-workspace-mcp-sidecar.sh
```

Workspace MCP Companion base URL:

```text
http://127.0.0.1:8787
```

Agent MCP URL for Workspace UI control:

```text
http://127.0.0.1:8787/mcp
```

The optional OpenBB data MCP is launched locally on:

```text
http://127.0.0.1:8790/mcp
```

Optional data MCP start script:

```bash
./backend/openbb-agent-tools/start-openbb-mcp.sh
```

Current optional data MCP registry entry:

```json
{
  "mcp": {
    "servers": {
      "openbb_data": {
        "url": "http://127.0.0.1:8790/mcp",
        "transport": "streamable-http",
        "connectionTimeoutMs": 30000
      }
    }
  }
}
```

Quick health checks:

```bash
lsof -iTCP:6900 -sTCP:LISTEN
lsof -iTCP:6901 -sTCP:LISTEN
curl http://127.0.0.1:8787/health
openclaw mcp show workspace_mcp --json
```

## Serenity agent CLI

For agent workflows, prefer the compact CLI over listing/calling MCP tools manually. It talks to the local OpenBB API backend and prints short, token-efficient summaries.

Agent operating protocol lives in:

```text
~/.agents/skills/operate-openbb-workspace/SKILL.md
```

Start the OpenBB API backend first:

```bash
./backend/openbb-agent-tools/start-openbb-api.sh
```

Common commands:

```bash
./backend/openbb-agent-tools/serenity-agent brief --limit 3
./backend/openbb-agent-tools/serenity-agent daily-brief --limit 8
./backend/openbb-agent-tools/serenity-agent radar --limit 5
./backend/openbb-agent-tools/serenity-agent scorecard DEMO1
./backend/openbb-agent-tools/serenity-agent evidence DEMO2 --limit 5
./backend/openbb-agent-tools/serenity-agent proposals
./backend/openbb-agent-tools/serenity-agent proposal-history
```

Dry-run an evidence proposal before writing research data:

```bash
./backend/openbb-agent-tools/serenity-agent dry-run-evidence DEMO1 \
  --level inferred \
  --source-type filing \
  --source "company update" \
  --date 2026-06-03 \
  --claim "Customer qualification evidence needs verification before promotion."
```

Use `--json` when a downstream agent needs structured output instead of compact text.

Create a pending evidence proposal:

```bash
./backend/openbb-agent-tools/serenity-agent propose-evidence DEMO1 \
  --level inferred \
  --source-type filing \
  --source "company update" \
  --date 2026-06-03 \
  --claim "Customer qualification evidence needs verification before promotion." \
  --risk "Still not primary-source confirmed." \
  --why-now "Action Inbox contains unverified DEMO1 evidence."
```

Approve or reject:

```bash
./backend/openbb-agent-tools/serenity-agent approve prop_...
./backend/openbb-agent-tools/serenity-agent reject prop_... --reason "Not enough primary-source support."
```

## Workspace agent CLI

For Workspace UI operations, prefer the compact CLI over hand-written Companion MCP JSON-RPC. It talks to the official Workspace MCP sidecar at `http://127.0.0.1:8787/mcp`.

Common commands:

```bash
./backend/openbb-agent-tools/workspace-agent health
./backend/openbb-agent-tools/workspace-agent backends
./backend/openbb-agent-tools/workspace-agent ensure-backend
./backend/openbb-agent-tools/workspace-agent refresh-backend BACKEND_ID
./backend/openbb-agent-tools/workspace-agent widgets --backend-id BACKEND_ID --query agent_serenity --limit 20
./backend/openbb-agent-tools/workspace-agent create-dashboard "Serenity Agent Ops"
./backend/openbb-agent-tools/workspace-agent read-dashboard DASHBOARD_ID
./backend/openbb-agent-tools/workspace-agent add-serenity-core DASHBOARD_ID
./backend/openbb-agent-tools/workspace-agent add-proposal-layer DASHBOARD_ID
./backend/openbb-agent-tools/workspace-agent add-external-evidence-layer DASHBOARD_ID --symbol DEMO1
```

Use `--json` when a downstream agent needs the full MCP result.

## Mobile / Tailscale access

Tailscale is the preferred access path. Keep services off the public internet.

Expose OpenBB API backend for OpenBB Workspace over Tailscale:

```bash
./backend/openbb-agent-tools/start-workspace-backend-tailscale.sh
```

It prints a backend URL like:

```text
http://<tailscale-ip>:6900
```

Use that URL from phone/OpenBB Workspace when both devices are on the same tailnet.

## Serenity-style research backend

The workspace backend exposes Serenity-style research endpoints under `/agent/serenity/*`.

Endpoints:

- `/agent/serenity/radar` - ranked research radar with score, status, evidence summary, catalyst, and risk flags.
- `/agent/serenity/scorecard?symbol=DEMO2` - full single-name thesis card.
- `/agent/serenity/bottlenecks` - AI/semi bottleneck map.
- `/agent/serenity/evidence?symbol=DEMO2` - evidence chain by level.
- `/agent/serenity/catalysts?symbol=DEMO2` - catalyst and proof-point tracker.
- `/agent/serenity/proposals` - pending agent proposal queue.
- `/agent/serenity/proposal_history` - executed and rejected proposal history.
- `/agent/serenity/daily_brief` - pending proposals, action inbox and radar in one table.
- `/agent/serenity/approve_proposal` - approve and execute a proposal.
- `/agent/serenity/reject_proposal` - reject a proposal.
- `/agent/serenity/report` - writes a Markdown report to `./reports/`.

Editable local data:

```text
./backend/openbb-agent-tools/serenity/bottlenecks.json
./backend/openbb-agent-tools/serenity/candidates.json
./backend/openbb-agent-tools/serenity/evidence.json
./backend/openbb-agent-tools/serenity/catalysts.json
./backend/openbb-agent-tools/serenity/proposals.json
```

The backend works without paid API keys. If optional provider keys are configured, enrichment can improve automatically; otherwise endpoint rows report `source_status: degraded_public_only`.

Market data, fundamentals, news, earnings, and holdings-style workflows should use the official OpenBB Workspace widgets. Serenity keeps only a thin market enrichment layer for scorecard context and local risk flags such as `1M chase`, `near 52W high`, `high beta`, `rich fPE`, and `rev decel`.

Research language is intentionally non-advisory. Scores describe thesis quality and research priority, not expected return or transaction advice.
