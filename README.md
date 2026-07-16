# ==============================================================================
# README.md - PoC Prevenção à Fraude e KYC Bancário
# ==============================================================================

# 🏦 PoC - Sistema de Prevenção à Fraude e KYC Bancário

Sistema de agentes de IA para análise de risco e onboarding bancário com **Human-in-the-Loop**.

## 🛠️ Stack Tecnológico

| Componente | Tecnologia |
|---|---|
| **LLM** | Gemini 1.5 Flash (Google) |
| **Orquestração de Agentes** | LangGraph (StateGraph) |
| **Ferramentas** | MCP (Model Context Protocol) |
| **Backend API** | FastAPI + Uvicorn |
| **Frontend** | Streamlit |
| **Observabilidade** | LangFuse |
| **Linguagem** | Python 3.11+ |

## 🔄 Fluxo do Grafo

```
START
  │
  ▼
[Guardrail] ──── (invalido/fora de escopo) ───► END
  │
  ▼
[RAG Simulator] → carrega políticas de compliance
  │
  ▼
[MCP Investigador] → consulta score do CPF
  │
  ▼
[Orquestrador] → avalia risco
  │
  ├── (Risco Baixo/Alto) ──► [Resultado Final] ──► END
  │
  └── (Risco Médio) ──► [⏸️ PAUSA - Human-in-the-Loop]
                              │
                        Analista Decide
                              │
                        [Resultado Final] ──► END
```

## 🚀 Como Executar

### 1. Configurar Variáveis de Ambiente

```bash
# Copie o arquivo de exemplo
cp .env.example .env

# Edite o .env com suas chaves
# - GOOGLE_API_KEY: https://aistudio.google.com/app/apikey
# - LANGFUSE_PUBLIC_KEY e LANGFUSE_SECRET_KEY: https://cloud.langfuse.com
```

### 2. Executar com Docker (Recomendado)

```bash
# Certifique-se de que o Docker Desktop está rodando
docker-compose up --build
```

Acesse:
- **API (Swagger)**: http://localhost:8000/docs
- **Frontend (Streamlit)**: http://localhost:8501

### 3. Executar Localmente (sem Docker)

```bash
# Criar ambiente virtual
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Instalar dependências
pip install -r requirements.txt

# Iniciar a API (terminal 1)
uvicorn src.api.main:app --reload --port 8000

# Iniciar o Streamlit (terminal 2)
streamlit run src/frontend/app.py
```

## 🧪 CPFs de Teste Mockados

| CPF | Score | Resultado |
|---|---|---|
| `987.654.321-00` | 820 | ✅ Aprovação Automática (Risco Baixo) |
| `123.456.789-00` | 550 | ⏸️ Revisão Humana (Risco Médio) |
| `111.222.333-44` | 320 | ❌ Recusa Automática (Risco Alto) |

## 📁 Estrutura do Projeto

```
fraud_prevention_poc/
├── docs/
│   └── compliance_rules.txt    # Políticas de compliance (RAG)
├── src/
│   ├── api/main.py             # API FastAPI
│   ├── agents/
│   │   ├── state.py            # TypedDict do estado do grafo
│   │   └── graph.py            # StateGraph com todos os nós
│   ├── tools/mcp_server.py     # Servidor MCP (consulta CPF)
│   ├── core/config.py          # Configurações globais
│   └── frontend/app.py         # Interface Streamlit
├── .env.example                # Modelo de configuração
├── requirements.txt
├── docker-compose.yml
├── Dockerfile.api
└── Dockerfile.frontend
```
