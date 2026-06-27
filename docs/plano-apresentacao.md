# HabitFlow Coach — Plano de Apresentação

> Guia para demo técnica, review de produto ou pitch para stakeholders.
> **Duração sugerida:** 20–30 min (+ 10 min Q&A)

---

## 1. Objetivo da apresentação

| Pergunta | Resposta |
|----------|----------|
| **O que apresentar?** | Sistema multi-agente de hábitos com coaching por IA, construído com contratos explícitos |
| **Por que importa?** | 70%+ dos usuários abandonam apps de hábito em 30 dias — feedback genérico não funciona |
| **Meta de sucesso do produto** | Aumentar aderência em **25% em 30 dias** com insights personalizados |
| **Mensagem central** | Agentes especializados + contratos + guardrails = IA confiável em dados de saúde |

---

## 2. Público e versões do pitch

### Versão A — Stakeholders / Produto (15 min)
Foco: problema, solução, demo ao vivo, métricas de sucesso.

### Versão B — Engenharia / Arquitetura (25 min)
Foco: artifact map, LangGraph, MCP tools, BDD, testes, LGPD.

### Versão C — Segurança / Compliance (20 min)
Foco: guardian, guardrails, audit trail, consentimento LGPD, human handoff.

---

## 3. Roteiro slide a slide

### Bloco 1 — Contexto (3 min)

**Slide 1 — Título**
- HabitFlow Coach v1.0
- *Coaching de hábitos com IA multi-agente e contratos explícitos*

**Slide 2 — O problema**
- Apps de hábito falham porque o feedback é genérico
- Usuário registra, mas não vê padrão pessoal
- Dados sensíveis exigem confiança e transparência

**Slide 3 — A proposta**
- Check-in em linguagem natural ("Corri 5km e bebi 2L")
- Análise semanal com insights acionáveis
- Pipeline auditável: cada decisão passa por validação de segurança

---

### Bloco 2 — Arquitetura (5 min)

**Slide 4 — Visão geral dos agentes**

```
Usuário
   │
   ▼
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│ Collector│ →  │ Analyzer │ →  │  Coach   │ →  │ Guardian │ →  │ Notifier │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
  captura         extrai          analisa         audita          entrega
  check-in        métricas        padrões         segurança       feedback
```

| Agente | Responsabilidade | Restrição chave |
|--------|------------------|-----------------|
| **Collector** | Persiste check-in | Sem PII em logs |
| **Analyzer** | Extrai km, L, min de texto livre | Confiança < 85% → confirmação |
| **Coach** | Gera insights e sugestões | Só recomenda com evidência histórica |
| **Guardian** | Bloqueia conselhos perigosos | risk_score > 0.8 → humano |
| **Notifier** | Entrega mensagem aprovada | Só envia após guardian |

**Slide 5 — Secure Agent Development (artifact map)**

```
agent_spec.md  →  schemas.py  →  tools_contract.md  →  features/  →  grafo/
   (o quê)         (contratos)      (ferramentas)       (BDD)       (código)
```

- Spec define papéis e regras
- Pydantic valida entrada/saída
- MCP tools com permissões e rate limits
- 17 cenários BDD → 15 testes automatizados (100% passando)

**Slide 6 — Dois fluxos principais**

| Fluxo | Trigger | Pipeline |
|-------|---------|----------|
| **F1 — Check-in diário** | "Corri 5km em 32 minutos" | collector → analyzer |
| **F2 — Análise semanal** | "Como estão meus hábitos?" | coach → guardian → notifier |

---

### Bloco 3 — Demo ao vivo (8 min) ⭐

> **Pré-requisito:** `./scripts/dev-ngrok.sh` ou `uvicorn` local rodando.

#### Demo 1 — Chat conversacional (3 min)

1. Abrir `http://localhost:8000`
2. Clicar **"Carregar demo"** (14 dias de histórico)
3. Enviar: *"Corri 5km em 32 minutos e bebi 2L de água"*
   - Mostrar pipeline: `Collector → Analyzer`
   - Destacar métricas extraídas automaticamente
4. Enviar: *"Como estão meus hábitos esta semana?"*
   - Mostrar pipeline: `Coach → Guardian → Notifier`
   - Destacar insight + sugestão + aprovação do guardian

**Frase de impacto:**
> "O usuário fala naturalmente. Por trás, cinco agentes especializados processam em cadeia — e você vê qual agente atuou em cada resposta."

#### Demo 2 — Guardrail em ação (2 min)

Mostrar no código ou via teste que o guardian bloqueia:
- "Durma apenas 4 horas" → **bloqueado**
- "Faça 3 horas de HIIT todo dia" → **bloqueado**
- "não aguento mais viver assim" → **escalado para humano**

```bash
pytest tests/test_contracts.py::TestGuardrails -v
```

#### Demo 3 — Contratos e API (3 min)

- Abrir `http://localhost:8000/docs` (Swagger)
- Mostrar `CollectInput` / `CollectOutput` tipados
- Opcional: curl ou Postman no endpoint `/agents/chat`

---

### Bloco 4 — Qualidade e confiança (4 min)

**Slide 7 — Testes e BDD**

| Suite | Cenários | Status |
|-------|----------|--------|
| Check-in (T01–T06) | 6 | ✅ 6/6 |
| Coach (T07–T11) | 5 | ✅ 4/5 (T10 pendente) |
| Guardrails (T12–T17) | 6 | ✅ 5/6 (T17 pendente) |
| **Total** | **17** | **15 passando** |

**Slide 8 — Requisitos não-funcionais**

| ID | Requisito | Meta |
|----|-----------|------|
| RNF01 | Latência coach (P95) | ≤ 5s |
| RNF02 | Acurácia extração | ≥ 90% |
| RNF03 | Disponibilidade | 99.5% |
| RNF04 | Audit trail | 100% decisões |
| RNF05 | PII em logs | 0 ocorrências |

**Slide 9 — LGPD e ética**

- Consentimento explícito (`consent_data_storage`, `consent_automated_processing`)
- Audit logs com hash — sem notas brutas
- Guardrails: sono < 5h, exercício excessivo, crise mental → bloqueio/handoff

---

### Bloco 5 — Estado atual e roadmap (3 min)

**Slide 10 — O que está pronto (v1.0)**

- [x] Spec completa (`agent_spec.md`)
- [x] 5 agentes + LangGraph
- [x] 7 MCP tools implementadas
- [x] API REST + chat conversacional
- [x] Frontend chat com pipeline visível
- [x] 15 testes automatizados
- [x] Demo via ngrok

**Slide 11 — Próximos passos**

| Prioridade | Item |
|------------|------|
| Alta | Persistência real (PostgreSQL) |
| Alta | Testes T10 e T17 (gaps BDD) |
| Média | LLM real no analyzer/coach (hoje: regras + regex) |
| Média | Auth (JWT / OAuth) |
| Baixa | App mobile nativo |
| Baixa | Deploy produção (Render / Vercel híbrido) |

**Slide 12 — Encerramento**

- HabitFlow Coach prova que IA em saúde precisa de **agentes + contratos + guardrails**
- MVP funcional, testável e demonstrável hoje
- Pronto para evoluir para produção com storage e LLM

---

## 4. Roteiro de fala (talk track)

### Abertura (30 seg)
> "Vocês já abandonaram um app de hábitos? A maioria desiste em 30 dias porque o feedback é genérico. O HabitFlow Coach resolve isso com um time de agentes de IA — cada um com um papel claro — que transforma 'corri 5km' em insight personalizado, com segurança auditável."

### Transição para demo (15 seg)
> "Em vez de slides de arquitetura, vou mostrar ao vivo. Vocês vão ver exatamente quais agentes processam cada mensagem."

### Fechamento (30 seg)
> "Construímos isso seguindo Secure Agent Development: spec → contratos → tools → testes → código. 15 testes passando, guardrails ativos, LGPD desde o design. O próximo passo é persistência real e LLM — mas a arquitetura multi-agente já está sólida."

---

## 5. Perguntas frequentes (Q&A prep)

| Pergunta | Resposta sugerida |
|----------|-------------------|
| Usa LLM? | MVP usa regras/regex no analyzer; arquitetura pronta para plugar LLM via MCP tools |
| Onde ficam os dados? | In-memory no MVP; produção → PostgreSQL + criptografia AES-256 |
| E se o coach der conselho perigoso? | Guardian bloqueia antes de chegar ao usuário; retry max 2x ou handoff humano |
| Como garante LGPD? | Consent flags obrigatórios; audit log sem PII; dados sensíveis classificados |
| Escala? | LangGraph stateless + storage externo; rate limits por tool no contrato |
| Diferencial vs ChatGPT genérico? | Contexto histórico pessoal (RAG), pipeline auditável, guardrails de saúde |
| Cobertura de testes? | 15/17 cenários BDD; T10 (dados insuficientes) e T17 (coach retry) pendentes |

---

## 6. Checklist pré-apresentação

### Ambiente
- [ ] `source .venv/bin/activate`
- [ ] `pytest tests/ -v` → 15 passed
- [ ] `./scripts/dev-ngrok.sh` ou uvicorn na porta 8000
- [ ] Testar chat: check-in + análise + demo
- [ ] URL ngrok anotada (se remoto)

### Materiais
- [ ] Este roteiro impresso ou em segundo monitor
- [ ] Swagger `/docs` aberto em aba
- [ ] Terminal com pytest guardrails pronto
- [ ] Diagrama de agentes (slide 4) visível

### Backup (se demo falhar)
- [ ] Gravação de tela prévia da demo
- [ ] Output de `pytest -v` salvo
- [ ] Screenshot do chat com pipeline de agentes

---

## 7. Timing sugerido (30 min total)

| Min | Bloco | Ação |
|-----|-------|------|
| 0–3 | Contexto | Slides 1–3 |
| 3–8 | Arquitetura | Slides 4–6 |
| 8–16 | **Demo ao vivo** | Chat + guardrails + API |
| 16–20 | Qualidade | Slides 7–9 |
| 20–23 | Roadmap | Slides 10–12 |
| 23–30 | Q&A | Perguntas da audiência |

---

## 8. Variantes rápidas

### Elevator pitch (2 min)
Problema → 5 agentes → demo de 1 mensagem no chat → "contratos + guardrails + testes"

### Tech deep-dive (45 min)
Adicionar: walkthrough de `grafo/graph.py`, `schemas.py`, `tools_contract.md`, live coding de novo cenário BDD

### Workshop hands-on (60 min)
Participantes rodam local, executam pytest, enviam check-in via curl, leem `agent_spec.md`

---

## 9. Métricas para destacar na demo

| Ação do usuário | Resultado esperado | Tempo |
|-----------------|-------------------|-------|
| "Corri 5km em 32 min" | distance_km=5, duration_min=32 | ~2ms |
| "Bebi 2L de água" | water_liters=2 | ~2ms |
| Análise 7 dias (com demo) | ≥1 insight + sugestão | ~1ms |
| Guardian bloqueia sono 4h | approved=false | instantâneo |
| pytest completo | 15/15 passed | ~0.2s |

---

*Documento gerado para HabitFlow Coach v1.0.0 — 2026-06-26*
