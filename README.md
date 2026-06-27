# HabitFlow Coach

Contract-oriented multi-agent system for personal habit tracking with AI coaching.

Based on the **Secure Agent Development** artifact map:

```
agent_spec.md  →  schemas.py  →  tools_contract.md  →  features/  →  grafo/
```

## Artifact Map

| Artifact | Path | Description |
|---|---|---|
| **agent_spec.md** | `./agent_spec.md` | Roles, objectives, restrictions, contract rules |
| **schemas.py** | `./schemas/schemas.py` | Pydantic validation for inputs, outputs, state |
| **tools_contract.md** | `./tools_contract.md` | MCP tool signatures, permissions, limits |
| **features/** | `./features/*.feature` | BDD acceptance tests (T01–T17) |
| **grafo/** | `./grafo/graph.py` | LangGraph orchestration + agent nodes |
| **frontend/** | `./frontend/` | UI web simplista (HTML/CSS/JS) |

## Quick Start

```bash
cd habitflow-coach
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run tests (maps to BDD scenarios)
pytest tests/ -v

# Start API + frontend
uvicorn api.main:app --reload --port 8000
# Open http://localhost:8000
```

## API Endpoints

| Method | Path | Flow |
|---|---|---|
| POST | `/agents/habit/collect` | F1: Daily check-in |
| POST | `/agents/coach/analyze` | F2: Weekly coach analysis |
| GET | `/agents/coach/status/{id}` | Contract status |
| POST | `/agents/chat` | Chat conversacional (roteia agentes) |
| POST | `/demo/seed/{user_id}` | Seed demo data |

## Example: Check-in

```bash
curl -X POST http://localhost:8000/agents/habit/collect \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "entries": [
      {"habit_id": "exercise", "value": true, "note": "Corri 5km em 32 minutos"},
      {"habit_id": "water", "value": true, "note": "Bebi 2L de água"}
    ],
    "mood_emoji": "💪",
    "timestamp": "2026-06-26T22:00:00Z",
    "consent_data_storage": true
  }'
```

## Example: Coach Analysis

```bash
# Seed demo data first
curl -X POST http://localhost:8000/demo/seed/550e8400-e29b-41d4-a716-446655440000

curl -X POST http://localhost:8000/agents/coach/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "period_days": 7,
    "consent_automated_processing": true
  }'
```

## Agent Pipeline

```
Flow 1: collector → analyzer → [user_review | END]
Flow 2: coach → guardian → [notifier | coach_retry | human_handoff]
```

## Team Roles

| Role | Artifact ownership |
|---|---|
| Product | `agent_spec.md` |
| Dev Backend | `schemas/`, `grafo/`, `tools/` |
| QA | `features/`, `tests/` |
| Security | `tools_contract.md` permissions |
