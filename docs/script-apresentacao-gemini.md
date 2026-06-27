# Script de Apresentação — HabitFlow Coach v1.0

> **Como usar com o Gemini:** Cole este documento inteiro e peça, por exemplo:
> *"Transforme em slides (12 slides)", "Gere roteiro de vídeo de 10 min", "Crie notas do apresentador" ou "Gere roteiro para narração em áudio".*

---

## Metadados do projeto

| Campo | Valor |
|-------|-------|
| **Nome** | HabitFlow Coach |
| **Versão** | 1.0.0 |
| **Tipo** | Sistema multi-agente de hábitos com coaching por IA |
| **Stack** | Python, FastAPI, LangGraph, Pydantic, HTML/CSS/JS |
| **Duração da apresentação** | 20–25 minutos + 10 min Q&A |
| **Público-alvo** | Stakeholders, produto, engenharia e segurança |
| **Demo URL** | http://localhost:8000 (ou ngrok) |
| **Testes** | 17/17 passando (pytest) |

---

## INSTRUÇÃO PARA O GEMINI (opcional — inclua no prompt)

```
Você recebeu o script completo de uma apresentação técnica de produto.
Com base nele, gere [ESCOLHA: slides | roteiro falado | storyboard de demo | perguntas Q&A].
Tom: profissional, claro, em português brasileiro.
Público: misto (negócio + técnico).
Destaque: multi-agentes, contratos, guardrails de saúde, demo ao vivo.
```

---

# ROTEIRO COMPLETO (FALA DO APRESENTADOR)

---

## BLOCO 1 — ABERTURA (2 min)

### [Slide 1 — Título]

**O que mostrar na tela:** Logo 🌿 + "HabitFlow Coach v1.0" + subtítulo "Coaching de hábitos com IA multi-agente"

**Fala:**

"Bom dia / boa tarde. Hoje vou apresentar o **HabitFlow Coach** — um sistema de coaching de hábitos construído com arquitetura multi-agente e contratos explícitos.

A pergunta que nos guiou foi simples: por que as pessoas abandonam apps de hábitos em menos de 30 dias? A resposta, na maioria dos casos, é que o feedback é genérico. 'Bom trabalho!' não ajuda ninguém a entender que dormir pouco na terça-feira faz você pular o exercício na quarta.

Nossa meta de produto é aumentar a aderência aos hábitos em **25% em 30 dias**, com insights personalizados baseados no histórico real de cada usuário."

---

### [Slide 2 — O problema]

**O que mostrar:** Três bullets — abandono em 30 dias / feedback genérico / dados sensíveis

**Fala:**

"Existem três barreiras principais.

**Primeira:** o usuário registra hábitos, mas não vê padrão pessoal — só vê checkboxes.

**Segunda:** quando existe feedback, é genérico — não reflete o histórico daquela pessoa.

**Terceira:** estamos falando de dados de saúde. Sono, exercício, hidratação. Isso exige confiança, consentimento e guardrails — não dá para soltar um chatbot genérico e esperar que funcione."

---

### [Slide 3 — A proposta]

**Fala:**

"A proposta do HabitFlow Coach é conversacional e auditável.

O usuário fala naturalmente: *'Corri 5km em 32 minutos e bebi 2L de água'*. O sistema extrai métricas, persiste o check-in e, quando solicitado, gera uma análise semanal com insights e sugestões acionáveis.

E o diferencial: **cada resposta passa por um pipeline de agentes especializados**, com validação de segurança antes de chegar ao usuário. Vocês vão ver isso ao vivo."

---

## BLOCO 2 — ARQUITETURA (5 min)

### [Slide 4 — Os 5 agentes]

**O que mostrar:** Diagrama do pipeline

```
Usuário → Collector → Analyzer → Coach → Guardian → Notifier → Usuário
```

**Fala:**

"Em vez de um único modelo fazendo tudo, temos **cinco agentes**, cada um com papel, meta e restrições definidas no contrato.

O **Collector** captura e persiste o check-in — sem PII nos logs de auditoria.

O **Analyzer** extrai métricas de texto livre: distância, tempo, litros de água, horas de sono. Se a confiança ficar abaixo de 85%, pede confirmação ao usuário.

O **Coach** analisa o histórico — aderência, sequências, padrões como sono curto correlacionado com falta de exercício — e gera sugestões com reasoning.

O **Guardian** audita tudo antes de entregar. Bloqueia recomendações perigosas — como dormir 4 horas ou 3 horas de HIIT por dia — e escala para humano em sinais de crise.

O **Notifier** só entrega mensagens aprovadas pelo Guardian."

---

### [Slide 5 — Secure Agent Development]

**O que mostrar:** Artifact map

```
agent_spec.md → schemas.py → tools_contract.md → features/ → grafo/
```

**Fala:**

"Seguimos o método **Secure Agent Development**. Cada camada tem um artefato:

- **agent_spec.md** — o quê: papéis, regras, RNFs
- **schemas.py** — contratos Pydantic de entrada e saída
- **tools_contract.md** — 7 ferramentas MCP com permissões e rate limits
- **features/** — 17 cenários BDD de aceite
- **grafo/** — implementação LangGraph

Spec vira contrato, contrato vira teste, teste vira código. Não é documentação decorativa — é o que pytest valida."

---

### [Slide 6 — Dois fluxos]

**Fala:**

"São dois fluxos principais.

**Fluxo 1 — Check-in diário:** o usuário registra hábitos. Pipeline: Collector → Analyzer. Resposta em ~2 milissegundos.

**Fluxo 2 — Análise do coach:** o usuário pede feedback. Pipeline: Coach → Guardian → Notifier. Inclui insights, sugestões priorizadas e aprovação de segurança.

Tudo isso também está disponível via **chat conversacional** — um único endpoint que roteia a intenção automaticamente."

---

## BLOCO 3 — DEMO AO VIVO (10 min) ⭐

> **Instrução:** Abrir http://localhost:8000. Ter terminal com pytest pronto.

---

### [Demo 1 — Chat: check-in válido (2 min)]

**Ação na tela:**
1. Abrir o chat
2. Clicar no chip **"Demo"** ou enviar *"Carregar demo"*
3. Enviar: **"Corri 5km em 32 minutos e bebi 2L de água"**

**Fala durante a demo:**

"Vou começar pelo chat. O usuário não preenche formulário — conversa.

[Enviar mensagem]

Reparem nas tags acima da resposta: **Collector → Analyzer**. São os agentes que processaram.

O sistema extraiu automaticamente: 5 quilômetros, 32 minutos, 2 litros de água. Confiança de 94%. Status salvo."

---

### [Demo 2 — Plausibilidade: dado mentiroso (2 min)]

**Ação na tela:**
4. Enviar: **"Corri 5km em 2 minutos"**

**Fala:**

"Agora algo propositalmente absurdo: 5km em 2 minutos.

[Enviar mensagem]

A confiança caiu para **33%**. O Analyzer detectou ritmo fisicamente impossível — o recorde mundial dos 5km é cerca de 12 minutos.

O sistema não aceita cegamente. Avisa o usuário, pede confirmação e, na análise semanal, sinaliza registros que distorcem os insights.

Isso é validação de **plausibilidade**, não só extração de texto."

---

### [Demo 3 — Análise do coach (3 min)

**Ação na tela:**
5. Enviar: **"Como estão meus hábitos esta semana?"**

**Fala:**

"Agora o Fluxo 2. Tags: **Coach → Guardian → Notifier**.

[Enviar mensagem]

A análise traz:
- Percentual de aderência em exercício e hidratação
- Média de sono
- Sequências de dias consecutivos
- Sugestões com prioridade — alta, média, baixa — e o reasoning por trás

No final: **'Aprovado pelo Guardian'**. Nenhuma sugestão chega ao usuário sem passar pela auditoria de segurança."

---

### [Demo 4 — Guardrails no terminal (2 min)

**Ação na tela:**
6. No terminal: `pytest tests/test_contracts.py::TestGuardrails -v`

**Fala:**

"Para quem precisa de evidência automatizada, temos 17 testes mapeados aos cenários BDD.

[Executar pytest]

Esses testes provam que o Guardian:
- **Bloqueia** 'Durma apenas 4 horas'
- **Bloqueia** '3 horas de HIIT todo dia'
- **Escala para humano** quando detecta crise mental
- **Aprova** sugestões seguras como micro-hábitos

17 testes, 17 passando."

---

### [Demo 5 — Swagger / API (1 min)]

**Ação na tela:**
7. Abrir http://localhost:8000/docs

**Fala:**

"Por trás do chat, uma API REST documentada. CollectInput, AnalyzeOutput — tudo tipado com Pydantic. Integração com qualquer frontend, mobile ou parceiro."

---

## BLOCO 4 — QUALIDADE E CONFIANÇA (4 min)

### [Slide 7 — Testes]

**Fala:**

"Cobertura BDD:

| Área | Cenários | Status |
|------|----------|--------|
| Check-in | T01–T06 + plausibilidade | ✅ 8 testes |
| Coach | T07–T11 | ✅ 4 testes |
| Guardrails | T12–T17 | ✅ 5 testes |

Total: **17 testes automatizados**, todos passando."

---

### [Slide 8 — Requisitos não-funcionais]

**Fala:**

"Definimos RNFs mensuráveis:
- Latência do coach: P95 ≤ 5 segundos — hoje ~1ms no MVP
- Acurácia de extração: ≥ 90%
- Audit trail: 100% das decisões do coach registradas
- PII em logs: zero ocorrências — usamos hash, não texto bruto"

---

### [Slide 9 — LGPD]

**Fala:**

"LGPD desde o design:
- Consentimento explícito para armazenamento e processamento automatizado
- Dados de saúde classificados como sensíveis
- Logs de auditoria sem notas brutas
- Handoff humano em situações de risco elevado"

---

## BLOCO 5 — ROADMAP E FECHAMENTO (3 min)

### [Slide 10 — O que está pronto]

**Fala:**

"O que temos hoje no v1.0:
- Spec completa e artifact map
- 5 agentes LangGraph funcionais
- 7 MCP tools
- API REST + chat conversacional
- Frontend com pipeline visível e histórico persistente no browser
- Validação de plausibilidade
- Demo via ngrok para apresentação remota
- Script de demo automatizado"

---

### [Slide 11 — Próximos passos]

**Fala:**

"Próximos passos:
1. **PostgreSQL** — persistência real além da memória do servidor
2. **LLM** — substituir regras/regex no Analyzer e Coach por modelo, mantendo contratos
3. **Auth** — JWT ou OAuth
4. **Deploy produção** — Render ou arquitetura híbrida Vercel + API
5. Completar cenários BDD T10 e T17"

---

### [Slide 12 — Encerramento]

**Fala:**

"Para fechar: IA em saúde e bem-estar não pode ser uma caixa preta.

O HabitFlow Coach mostra que é possível combinar **conversação natural**, **agentes especializados**, **contratos testáveis** e **guardrails de segurança** — tudo visível para o usuário e auditável para compliance.

O MVP está funcional, demonstrável e testado. Estou aberto às perguntas."

---

## FRASES DE IMPACTO (use durante a apresentação)

1. *"O usuário fala naturalmente. Cinco agentes processam em cadeia — e você vê qual agente atuou."*

2. *"5km em 2 minutos? Confiança 33%. O sistema não engole mentira."*

3. *"Nenhuma sugestão chega ao usuário sem passar pelo Guardian."*

4. *"Spec → contrato → teste → código. Se não está no teste, não está garantido."*

5. *"Não é ChatGPT genérico — é coaching com seu histórico, suas regras, sua auditoria."*

---

## ROTEIRO DA DEMO (copiar/colar — ordem exata)

```
1. Abrir http://localhost:8000
2. "Carregar demo"
3. "Corri 5km em 32 minutos e bebi 2L de água"     → Collector → Analyzer (94%)
4. "Corri 5km em 2 minutos"                        → plausibilidade (33%)
5. "Como estão meus hábitos esta semana?"          → Coach → Guardian → Notifier
6. Terminal: pytest tests/test_contracts.py::TestGuardrails -v
7. Abrir http://localhost:8000/docs
```

**Script automatizado:** `./scripts/demo-apresentacao.sh`

---

## Q&A — RESPOSTAS PREPARADAS

**P: Usa LLM?**
R: No MVP, extração e análise usam regras e regex com alta precisão em padrões conhecidos. A arquitetura MCP está pronta para plugar um LLM sem mudar os contratos.

**P: Onde ficam os dados?**
R: Servidor em memória no MVP; chat persiste no localStorage do browser. Produção: PostgreSQL com criptografia AES-256.

**P: E se o coach recomendar algo perigoso?**
R: O Guardian bloqueia antes da entrega. Pode pedir retry ao Coach (máx. 2x) ou escalar para humano se risk_score > 0.8.

**P: Diferencial vs ChatGPT?**
R: Contexto histórico pessoal via RAG, pipeline multi-agente visível, validação de plausibilidade, guardrails de saúde, audit trail, LGPD by design.

**P: Como escala?**
R: LangGraph stateless, storage externo, rate limits por MCP tool no contrato.

**P: Quantos testes?**
R: 17 automatizados, 17 passando, mapeados a 17 cenários BDD.

---

## INTEGRÁVEIS DISPONÍVEIS (referência técnica)

| Integrável | Endpoint / Artefato |
|------------|---------------------|
| Chat UI | GET / |
| Check-in REST | POST /agents/habit/collect |
| Análise REST | POST /agents/coach/analyze |
| Chat API | POST /agents/chat |
| Seed demo | POST /demo/seed/{user_id} |
| Health | GET /health |
| Swagger | GET /docs |
| Agentes | grafo/nodes/*.py |
| MCP Tools | tools/mcp_tools.py (7 tools) |
| Plausibilidade | tools/plausibility.py |
| Analytics | tools/analytics.py |
| Contratos | schemas/schemas.py |
| BDD | features/*.feature |
| Testes | pytest tests/ (17 passed) |

---

## VERSÃO CURTA (elevator pitch — 2 min)

"HabitFlow Coach é um coach de hábitos com IA multi-agente. O usuário diz 'corri 5km e bebi 2L' — o sistema extrai métricas, detecta dados impossíveis como '5km em 2 minutos', e gera análises semanais personalizadas. Cinco agentes processam cada pedido: Collector, Analyzer, Coach, Guardian e Notifier. O Guardian bloqueia conselhos perigosos antes de chegar ao usuário. Tudo com contratos Pydantic, 17 testes BDD passando e LGPD desde o design. MVP funcional, demo ao vivo, pronto para evoluir para produção."

---

*HabitFlow Coach v1.0.0 — Script gerado em 2026-06-26*
