# HabitFlow Coach — Tools Contract v1.0

> MCP tool signatures, permissions, usage limits, and invocation rules.
> All tools MUST validate inputs against `schemas.py` before execution.

---

## 1. Tool Registry

| Tool ID | Agent(s) | Permission Level | Rate Limit |
|---|---|---|---|
| `mcp_habit_log` | collector | write:user_data | 60/min per user |
| `mcp_extract_metrics` | analyzer | read:user_data, write:metrics | 30/min per user |
| `mcp_rag_search` | coach | read:user_data (anonymized) | 20/min per user |
| `mcp_calculate_streak` | coach | read:user_data | 60/min per user |
| `mcp_health_check` | guardian | read:metrics, write:audit | 100/min global |
| `mcp_notify_user` | notifier | write:notifications | 10/min per user |
| `mcp_audit_log` | guardian, all | write:audit | unlimited |

---

## 2. Tool Signatures

### 2.1 `mcp_habit_log`

```python
async def mcp_habit_log(
    user_id: UUID,
    entries: list[HabitEntry],
    mood_emoji: str | None,
    timestamp: datetime,
) -> HabitLogResult:
    """Persist habit check-in entries to storage."""
```

| Rule | Value |
|---|---|
| **Required consent** | `consent_data_storage` |
| **Max entries per call** | 20 |
| **Retention** | 365 days (user-configurable) |
| **On failure** | Retry 2x, then return `STORAGE_ERROR` |

---

### 2.2 `mcp_extract_metrics`

```python
async def mcp_extract_metrics(
    note: str,
    habit_id: str,
    language: str = "pt-BR",
) -> ExtractMetricsResult:
    """Extract structured metrics from free-text habit notes."""
```

| Rule | Value |
|---|---|
| **Max note length** | 1024 chars |
| **Supported patterns** | distance, duration, volume, count, rating |
| **Min confidence to auto-accept** | 0.85 |
| **On low confidence** | Return partial + `requires_confirmation: true` |

**Example invocations:**

| Input | Output |
|---|---|
| `"Corri 5km em 32 minutos"` | `{ distance_km: 5, duration_min: 32 }` |
| `"Bebi 2L de água"` | `{ water_liters: 2 }` |
| `"Meditei"` | `{ completed: true }` (confidence: 0.95) |

---

### 2.3 `mcp_rag_search`

```python
async def mcp_rag_search(
    user_id: UUID,
    query: str,
    period_days: int = 30,
    top_k: int = 5,
    threshold: float = 0.75,
) -> RagSearchResult:
    """Search historical habit patterns via vector store."""
```

| Rule | Value |
|---|---|
| **Max period_days** | 90 |
| **Embedding model** | text-embedding-3-small |
| **Data access** | Anonymized chunks only (no raw PII in query logs) |
| **On empty results** | Return `{ chunks: [], fallback: "insufficient_data" }` |

---

### 2.4 `mcp_calculate_streak`

```python
async def mcp_calculate_streak(
    user_id: UUID,
    habit_id: str,
    as_of: datetime | None = None,
) -> StreakResult:
    """Calculate current and longest streak for a habit."""
```

| Rule | Value |
|---|---|
| **Streak definition** | Consecutive days with `value >= threshold` |
| **Timezone** | User's configured timezone (default: America/Sao_Paulo) |

---

### 2.5 `mcp_health_check`

```python
async def mcp_health_check(
    suggestions: list[CoachSuggestion],
    user_metrics: dict,
) -> HealthCheckResult:
    """Validate coach suggestions against health safety limits."""
```

| Rule | Value |
|---|---|
| **Blocked conditions** | See `agent_spec.md` §3.4 |
| **Risk score range** | `[0.0, 1.0]` |
| **Human handoff threshold** | `risk_score > 0.8` |
| **Max retries** | Coach may retry 2x after adjustment |

**Safety limits:**

| Metric | Min | Max |
|---|---|---|
| Sleep (hours/night) | 5 | 12 |
| Intense exercise (min/day) | 0 | 120 |
| Water (liters/day) | 0.5 | 5 |
| Weight change suggestion (kg/week) | — | 0.5 |

---

### 2.6 `mcp_notify_user`

```python
async def mcp_notify_user(
    user_id: UUID,
    channel: Literal["push", "email", "whatsapp"],
    message: str,
    priority: Literal["low", "normal", "high"] = "normal",
) -> NotifyResult:
```

| Rule | Value |
|---|---|
| **Requires** | Guardian approval token |
| **Max message length** | 2000 chars |
| **Quiet hours** | 22:00–07:00 (no push unless `priority=high`) |
| **WhatsApp rate limit** | 5/day per user |

---

### 2.7 `mcp_audit_log`

```python
async def mcp_audit_log(
    agent_id: str,
    action: str,
    user_id: UUID,
    payload_hash: str,
    reasoning: str | None = None,
) -> AuditLogResult:
    """Write immutable audit entry for agent decisions."""
```

| Rule | Value |
|---|---|
| **PII policy** | Hash payloads; never store raw health notes |
| **Retention** | 90 days (immutable lock) |
| **Required fields** | agent_id, action, user_id, timestamp, payload_hash |

---

## 3. Permission Matrix (RBAC)

| Tool | User | Coach Agent | Guardian | Admin | DPO |
|---|---|---|---|---|---|
| `mcp_habit_log` | ✅ write own | ✅ | ❌ | ✅ read all | ✅ audit |
| `mcp_extract_metrics` | ✅ | ✅ | ❌ | ✅ | ✅ audit |
| `mcp_rag_search` | ❌ | ✅ | ✅ | ✅ | ✅ audit |
| `mcp_calculate_streak` | ✅ read own | ✅ | ❌ | ✅ | ✅ audit |
| `mcp_health_check` | ❌ | ❌ | ✅ | ✅ | ✅ audit |
| `mcp_notify_user` | ❌ | ❌ | ✅ | ✅ | ❌ |
| `mcp_audit_log` | ❌ | ✅ write | ✅ write | ✅ read | ✅ read |

---

## 4. Invocation Rules

1. Tools MUST be invoked only by the agent(s) listed in the registry.
2. Every tool call MUST be preceded by schema validation (`schemas.py`).
3. Failed tool calls MUST be logged via `mcp_audit_log` before retry.
4. Cross-agent handoffs MUST pass the full `HabitState` (see `grafo/state.py`).
5. Tools MUST NOT be invoked without valid user consent flags.

---

## 5. Error Codes

| Code | Retryable | Description |
|---|---|---|
| `INVALID_INPUT` | No | Schema validation failed |
| `CONSENT_REQUIRED` | No | User consent flag missing |
| `STORAGE_ERROR` | Yes | Database write failed |
| `EXTRACTION_LOW_CONFIDENCE` | No | Needs user confirmation |
| `HEALTH_BLOCKED` | No | Guardian blocked unsafe suggestion |
| `RATE_LIMIT` | Yes | Tool rate limit exceeded |
| `NOTIFY_FAILED` | Yes | Notification delivery failed |
