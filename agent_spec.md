# HabitFlow Coach — Agent Specification v1.0

> Contract-oriented multi-agent system for personal habit tracking with AI coaching.
> Artifact map: `agent_spec.md` → `schemas.py` → `tools_contract.md` → `features/` → `grafo/`

---

## 1. System Overview

| Field | Value |
|---|---|
| **Name** | HabitFlow Coach |
| **Version** | 1.0.0 |
| **Domain** | Personal habit tracking + AI coaching |
| **Architecture** | Multi-agent pipeline (LangGraph + MCP tools) |
| **Primary flows** | F1: Daily check-in · F2: Weekly coach analysis |

### Business Problem

Users abandon habit apps within 30 days because generic feedback does not reflect personal patterns.
**Success metric:** increase habit adherence by 25% within 30 days.

---

## 2. Agent Roles

### 2.1 Collector Agent (`collector`)

| Dimension | Definition |
|---|---|
| **Role** | Captures daily habit check-ins from the user |
| **Goal** | Register check-in in ≤ 3 taps; persist within 500ms |
| **Restrictions** | Must not store raw PII in logs; requires authenticated `user_id` |
| **Handoff to** | `analyzer` |

### 2.2 Analyzer Agent (`analyzer`)

| Dimension | Definition |
|---|---|
| **Role** | Extracts structured metrics from free-text notes |
| **Goal** | ≥ 92% extraction accuracy on known patterns |
| **Restrictions** | Confidence < 0.85 → handoff to user confirmation |
| **Handoff to** | `coach` (via RAG) or user review |

### 2.3 Coach Agent (`coach`)

| Dimension | Definition |
|---|---|
| **Role** | Personal habit coach — empathetic, data-driven |
| **Goal** | Generate ≥ 1 actionable insight per weekly analysis |
| **Restrictions** | Must cite reasoning; never recommend without historical evidence |
| **Handoff to** | `guardian` |

### 2.4 Guardian Agent (`guardian`)

| Dimension | Definition |
|---|---|
| **Role** | Health & privacy auditor |
| **Goal** | Zero unsafe recommendations; 100% PII masked in audit logs |
| **Restrictions** | Blocks feedback with `risk_score > 0.8`; triggers human handoff |
| **Handoff to** | `notifier` or human reviewer |

### 2.5 Notifier Agent (`notifier`)

| Dimension | Definition |
|---|---|
| **Role** | Delivers approved feedback to the user |
| **Goal** | 99% delivery rate for scheduled notifications |
| **Restrictions** | Only sends guardian-approved messages |
| **Handoff to** | END |

---

## 3. Contract Rules

### 3.1 Input Validation

- All requests MUST include a valid `user_id` (UUID v4).
- Timestamps MUST be ISO 8601 UTC.
- Habit entries MUST reference a known `habit_id` from the user's profile.

### 3.2 Output Guarantees

- Every agent response MUST include `processing_time_ms`.
- Confidence scores MUST be in range `[0.0, 1.0]`.
- Error responses MUST use the `ErrorSchema` defined in `schemas.py`.

### 3.3 Security & Privacy (LGPD)

- Health data classified as sensitive — requires explicit consent flag `consent_automated_processing`.
- Audit logs MUST NOT contain raw notes with identifiable health details.
- Encryption at rest: AES-256; in transit: TLS 1.3.

### 3.4 Ethical Guardrails

| Condition | Action |
|---|---|
| Sleep recommendation < 5h | Block + warn |
| Exercise > 120min/day intense | Block + suggest rest |
| Weight loss > 1kg/week suggested | Block + human handoff |
| Mental health crisis keywords detected | Immediate human handoff |

---

## 4. Orchestration Flow

```
START → collector → analyzer → [confidence check]
                                  ├─ ≥ 0.85 → rag_search → coach → guardian → notifier → END
                                  └─ < 0.85 → user_review → rag_search → ...
guardian:
  ├─ approved → notifier
  ├─ adjust → coach (retry, max 2)
  └─ risk > 0.8 → human_handoff
```

---

## 5. API Endpoints

| Method | Path | Agent | Contract |
|---|---|---|---|
| POST | `/agents/habit/collect` | collector + analyzer | `CollectInput` → `CollectOutput` |
| POST | `/agents/coach/analyze` | coach + guardian | `AnalyzeInput` → `AnalyzeOutput` |
| GET | `/agents/coach/status/{id}` | — | `StatusOutput` |
| GET | `/health` | — | `{ status: "ok" }` |

---

## 6. Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| RNF01 | Coach feedback latency (P95) | ≤ 5s |
| RNF02 | Metric extraction accuracy | ≥ 90% |
| RNF03 | Availability | 99.5% |
| RNF04 | Audit trail completeness | 100% of coach decisions |
| RNF05 | PII in logs | 0 occurrences |

---

## 7. Team Responsibilities

| Role | Owner | Artifacts |
|---|---|---|
| Product | Ana | `agent_spec.md`, acceptance criteria |
| Dev Backend | Bruno | `schemas.py`, `grafo/`, `tools/` |
| Dev Frontend | Carla | UI (future) |
| QA | Diego | `features/`, `tests/` |
| Security | Elena | `tools_contract.md` permissions, guardrails |

---

## 8. Version History

| Version | Date | Changes |
|---|---|---|
| 1.0.0 | 2026-06-26 | Initial specification |
