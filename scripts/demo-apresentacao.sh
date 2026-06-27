#!/usr/bin/env bash
# Demo dos integráveis — HabitFlow Coach
# Uso: ./scripts/demo-apresentacao.sh [BASE_URL]
# Exemplo: ./scripts/demo-apresentacao.sh http://localhost:8000

set -euo pipefail
BASE="${1:-http://127.0.0.1:8000}"
UID="550e8400-e29b-41d4-a716-446655440000"

bold()  { printf "\n\033[1m%s\033[0m\n" "$1"; }
dim()   { printf "  %s\n" "$1"; }
pause() { read -r -p "  [Enter para continuar]" _; }

bold "═══ HABITFLOW COACH — DEMO INTEGRÁVEIS ═══"
dim "Base URL: $BASE"
dim "Abra também: $BASE (chat) | $BASE/docs (Swagger)"
pause

bold "1/8 — Health check"
curl -s "$BASE/health" | python3 -m json.tool
pause

bold "2/8 — F1 Check-in válido (API REST)"
curl -s -X POST "$BASE/agents/habit/collect" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$UID\",
    \"entries\": [{\"habit_id\": \"exercise\", \"value\": true, \"note\": \"Corri 5km em 32 minutos\"}],
    \"timestamp\": \"2026-06-26T22:00:00Z\",
    \"consent_data_storage\": true
  }" | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'status={d[\"status\"]} conf={d[\"confidence\"]:.0%} metrics={d[\"extracted_metrics\"]}')"
pause

bold "3/8 — F1 Check-in IMPROVÁVEL (plausibilidade → confiança 33%)"
curl -s -X POST "$BASE/agents/habit/collect" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$UID\",
    \"entries\": [{\"habit_id\": \"exercise\", \"value\": true, \"note\": \"Corri 5km em 2 minutos\"}],
    \"timestamp\": \"2026-06-26T23:00:00Z\",
    \"consent_data_storage\": true
  }" | python3 -c "
import sys,json
d=json.load(sys.stdin)
print(f'status={d[\"status\"]} conf={d[\"confidence\"]:.0%}')
for w in d.get('plausibility_warnings',[]): print(f'  ⚠️  {w}')
"
pause

bold "4/8 — Seed demo (14 dias) + F2 Análise coach"
curl -s -X POST "$BASE/demo/seed/$UID" | python3 -m json.tool
echo ""
curl -s -X POST "$BASE/agents/coach/analyze" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\": \"$UID\", \"period_days\": 7, \"consent_automated_processing\": true}" \
  | python3 -c "
import sys,json
d=json.load(sys.stdin)
print(f'guardian_approved={d[\"guardian_approved\"]} risk={d[\"risk_score\"]}')
for i in d['insights']: print(f'  📊 {i[\"pattern\"]}')
for s in d['suggestions']: print(f'  💡 [{s[\"priority\"]}] {s[\"action\"]}')
"
pause

bold "5/8 — Chat integrado (4 mensagens)"
for MSG in \
  "Corri 5km em 32 minutos e bebi 2L de água" \
  "Corri 5km em 2 minutos" \
  "Carregar demo" \
  "Como estão meus hábitos esta semana?"
do
  echo ""
  dim "👤 $MSG"
  curl -s -X POST "$BASE/agents/chat" \
    -H "Content-Type: application/json" \
    -d "{\"user_id\": \"$UID\", \"message\": \"$MSG\", \"consent\": true}" \
    | python3 -c "
import sys,json
d=json.load(sys.stdin)
agents=' → '.join(d['agents']) or '—'
print(f'  🤖 intent={d[\"intent\"]} | {agents}')
print(f'  {d[\"reply\"][:150]}...')
"
done
pause

bold "6/8 — Guardrails (pytest)"
cd "$(dirname "$0")/.."
source .venv/bin/activate 2>/dev/null || true
pytest tests/test_contracts.py::TestGuardrails -v --tb=no -q
pause

bold "7/8 — Testes completos (17 cenários BDD)"
pytest tests/ -q --tb=no
pause

bold "8/8 — Integráveis disponíveis"
cat << 'EOF'

  CAMADA          ENDPOINT / ARTEFATO              O QUE MOSTRA
  ─────────────────────────────────────────────────────────────────
  UI Chat         GET  /                         Conversa + pipeline agentes
  API REST        POST /agents/habit/collect      F1: check-in + métricas
                  POST /agents/coach/analyze      F2: insights + sugestões
                  POST /agents/chat               NL → roteamento automático
                  POST /demo/seed/{user_id}        Histórico demo 14 dias
                  GET  /health                    Status do serviço
  Swagger         GET  /docs                       Contratos Pydantic
  Agentes         grafo/nodes/*.py                 5 agentes LangGraph
  MCP Tools       tools/mcp_tools.py               7 ferramentas integradas
  Plausibilidade  tools/plausibility.py           Detecta dados mentirosos
  Contratos       schemas/schemas.py              CollectInput/Output, etc.
  BDD             features/*.feature              17 cenários de aceite
  Testes          pytest tests/                 17 passed
  Spec            agent_spec.md                   Papéis, RNFs, LGPD
  Ngrok           ./scripts/dev-ngrok.sh          Demo pública

EOF

bold "✅ Demo concluída — boa apresentação!"
