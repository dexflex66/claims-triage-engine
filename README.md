# Claims Triage Engine

[![Sponsor](https://img.shields.io/badge/Sponsor-%40dexflex66-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/dexflex66)
[![License](https://img.shields.io/badge/license-MIT-blue)](#)

A deterministic, auditable rule-based triage engine and **MCP Server** for regulated AI & review workflows where decisions must be explainable, not just probable.

Every decision the engine produces — `APPROVE` (`COMMIT`), `REJECT`, or `REVIEW` (`ABSTAIN`) — is deterministically traced back to the exact required inputs, conflict checks, provenance reliability weights (`rho`), and recommended next actor. Suitable as a deterministic guardrail layer for LLM/multi-agent systems in insurance, healthcare prior-authorisation, and compliance.

Adapted here with ready-to-run US X12 278/837-style and India pre-authorisation policies, simulated payer connectors, acknowledgement polling, and outcome closure.

## Stack
Python · FastAPI · PostgreSQL · Docker · Stdio MCP Server

## Install as Python SDK, CLI & MCP Server

```bash
pip install git+https://github.com/dexflex66/claims-triage-engine.git

# Evaluate a claim request deterministically
claims-triage evaluate --input fixtures/us/compile_request.json --json

# Inspect policy thresholds, required fields, and provenance weights
claims-triage inspect-policy --country US --json
```

Use `claims-triage-mcp` inside **Claude Desktop, Cursor, or Antigravity** as a stdio MCP compliance guardrail:

```json
{
  "mcpServers": {
    "claims-triage": {
      "command": "claims-triage-mcp"
    }
  }
}
```

## Run Full FastAPI + Docker Stack Locally

```bash
git clone https://github.com/dexflex66/claims-triage-engine
cd claims-triage-engine
docker compose up
```

Automated unit & integration tests cover deterministic policy compilation, CLI/MCP guardrails, connector flows, idempotency, audit trail, and failure modes.

---

## Insiders Edition & Enterprise Regulated AI Engineering

| Track | What You Get | Access |
|---|---|---|
| **Open-Source Core (MIT)** | Standalone deterministic policy compiler, US & India prior-auth schemas, `claims-triage` CLI & `claims-triage-mcp` server | Free (`pip install git+https://github.com/dexflex66/claims-triage-engine.git`) |
| **Claims Triage Insiders (`$49–$149/mo`)** | Tamper-evident SHA-256 compliance audit bundle exporters, regulator-ready Markdown certificates, priority issue triage & monthly 1-on-1 architecture calls | [Sponsor `@dexflex66`](https://github.com/sponsors/dexflex66) |
| **Engineering Retainers & Custom Sprints (`$399–$2,500/mo` or `$500–$1,500` one-time)** | Custom policy schemas, payer/EHR/clearinghouse connectors, LLM agent guardrail pipelines & dedicated hands-on engineering hours | [Sponsor `@dexflex66`](https://github.com/sponsors/dexflex66) |
