"""
src/api/main.py
===============
API FastAPI para interação com o grafo LangGraph de KYC.

ENDPOINTS:
- POST /api/chat/start     → Inicia uma nova sessão de chat e roda o grafo.
- POST /api/chat/resume    → Retoma um grafo pausado com a decisão do analista.
- GET  /api/chat/status/{thread_id} → Retorna o estado atual de uma sessão.
- GET  /health             → Health check da aplicação.
- GET  /                   → Informações da API.

THREAD_ID:
Cada sessão de análise tem um `thread_id` único (UUID). O LangGraph usa este
ID para salvar e recuperar o estado do grafo no MemorySaver (checkpointer).
Isso permite que múltiplas análises ocorram em paralelo sem conflito de estado.
"""

import uuid
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from src.agents.graph import kyc_graph
from src.core.config import settings

# =============================================================================
# INICIALIZAÇÃO DA APLICAÇÃO
# =============================================================================

app = FastAPI(
    title="PoC - Prevenção à Fraude e KYC Bancário",
    description=(
        "API para análise de risco e onboarding bancário com agentes de IA. "
        "Utiliza LangGraph para orquestração, Gemini como LLM, e suporte a "
        "Human-in-the-Loop para casos de risco médio."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configuração de CORS para permitir requisições do Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção: especifique apenas a origem do frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# SCHEMAS (Pydantic Models)
# =============================================================================

class ChatStartRequest(BaseModel):
    """Payload para iniciar uma nova sessão de chat."""
    message: str = Field(
        ...,
        description="Mensagem inicial do usuário (deve conter o CPF para análise)",
        example="Quero analisar o CPF 123.456.789-00 para onboarding.",
    )
    thread_id: Optional[str] = Field(
        default=None,
        description="ID de sessão opcional. Se não fornecido, um UUID será gerado automaticamente.",
    )


class ChatResumeRequest(BaseModel):
    """Payload para retomar um grafo pausado (Human-in-the-Loop)."""
    thread_id: str = Field(
        ...,
        description="ID da sessão que está pausada aguardando aprovação humana.",
    )
    aprovado: bool = Field(
        ...,
        description="Decisão do analista: True para aprovar, False para recusar.",
    )
    analista: Optional[str] = Field(
        default="Analista",
        description="Nome do analista responsável pela decisão (para auditoria).",
    )


class ChatResponse(BaseModel):
    """Resposta padrão da API após execução do grafo."""
    thread_id: str
    messages: list[str]
    pausado: bool = Field(
        description="True se o grafo está pausado aguardando decisão humana."
    )
    risco: Optional[str] = None
    score: Optional[int] = None
    aprovado: Optional[bool] = None
    dados_cliente: Optional[dict[str, Any]] = None
    status: str = "ok"


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def _extract_response_messages(graph_output: Any, config: dict) -> tuple[list[str], bool]:
    """
    Extrai as mensagens do assistente do output do grafo e verifica se está pausado.
    
    O LangGraph retorna o estado completo após cada execução. Esta função
    extrai apenas as mensagens AIMessage para retornar ao cliente.
    
    Returns:
        tuple: (lista_de_mensagens, esta_pausado)
    """
    from langchain_core.messages import AIMessage as AI
    
    # Obtém o estado atual do grafo via `get_state`
    state = kyc_graph.get_state(config)
    
    # Verifica se o grafo está pausado (há próximos passos pendentes)
    esta_pausado = bool(state.next)
    
    # Extrai mensagens do assistente do histórico
    mensagens = []
    for msg in state.values.get("messages", []):
        if isinstance(msg, AI):
            mensagens.append(msg.content)
    
    return mensagens, esta_pausado, state.values


# =============================================================================
# ENDPOINTS
# =============================================================================

@app.get("/", tags=["Info"])
def root():
    """Informações gerais da API."""
    return {
        "nome": "PoC Prevenção à Fraude e KYC",
        "versao": "1.0.0",
        "status": "online",
        "docs": "/docs",
        "endpoints": {
            "iniciar_chat": "POST /api/chat/start",
            "retomar_chat": "POST /api/chat/resume",
            "status_chat": "GET /api/chat/status/{thread_id}",
        },
    }


@app.get("/health", tags=["Info"])
def health_check():
    """Health check da aplicação."""
    return {"status": "healthy", "ambiente": settings.app_env}


@app.post("/api/chat/start", response_model=ChatResponse, tags=["Chat"])
def start_chat(request: ChatStartRequest):
    """
    Inicia uma nova sessão de análise de crédito e KYC.
    
    Executa o grafo LangGraph completo (ou até o ponto de interrupção no
    caso de risco médio). Retorna o resultado da análise e indica se o
    processo está pausado aguardando aprovação humana.
    
    **Exemplo de uso:**
    - CPF 123.456.789-00: Score 550 (Risco Médio) → Pausa para revisão
    - CPF 987.654.321-00: Score 820 (Risco Baixo) → Aprovação automática
    - CPF 111.222.333-44: Score 320 (Risco Alto) → Recusa automática
    """
    # Gera um thread_id único se não fornecido
    thread_id = request.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    # Estado inicial do grafo
    initial_state = {
        "messages": [HumanMessage(content=request.message)],
        "cpf_analise": "",
        "score": 0,
        "risco": "",
        "aprovado": False,
        "dados_mcp": None,
        "politicas_compliance": "",
        "decisao_humana": None,
    }
    
    try:
        # Executa o grafo. O invoke para automaticamente se:
        # 1. Chegar ao END
        # 2. Atingir um nó com interrupt_before
        kyc_graph.invoke(initial_state, config)
        
        # Extrai resultados do estado salvo no checkpointer
        mensagens, pausado, state_values = _extract_response_messages(None, config)
        
        return ChatResponse(
            thread_id=thread_id,
            messages=mensagens,
            pausado=pausado,
            risco=state_values.get("risco"),
            score=state_values.get("score"),
            aprovado=state_values.get("aprovado"),
            dados_cliente=state_values.get("dados_mcp"),
            status="pausado_aguardando_analista" if pausado else "concluido",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro durante a análise: {str(e)}"
        )


@app.post("/api/chat/resume", response_model=ChatResponse, tags=["Chat"])
def resume_chat(request: ChatResumeRequest):
    """
    Retoma um processo de análise pausado com a decisão do analista humano.
    
    Este endpoint é chamado pelo frontend Streamlit quando o analista clica
    em "Aprovar" ou "Recusar" no painel de Human-in-the-Loop.
    
    O LangGraph retoma a execução do ponto exato onde foi pausado
    (antes do `human_approval_node`), injeta a decisão no estado e
    continua até o END.
    """
    config = {"configurable": {"thread_id": request.thread_id}}
    
    # Verifica se o thread_id existe e está pausado
    try:
        state = kyc_graph.get_state(config)
    except Exception:
        raise HTTPException(
            status_code=404,
            detail=f"Sessão '{request.thread_id}' não encontrada."
        )
    
    if not state.next:
        raise HTTPException(
            status_code=400,
            detail="Esta sessão não está pausada ou já foi concluída."
        )
    
    # Injeta a decisão humana no estado do grafo antes de retomar
    # Isso é feito através do `update_state` do LangGraph
    kyc_graph.update_state(
        config,
        {"decisao_humana": request.aprovado},
    )
    
    try:
        # Retoma a execução do grafo do ponto de interrupção
        # Passar `None` como input retoma o grafo sem adicionar novas mensagens
        kyc_graph.invoke(None, config)
        
        # Extrai o resultado final
        mensagens, pausado, state_values = _extract_response_messages(None, config)
        
        return ChatResponse(
            thread_id=request.thread_id,
            messages=mensagens,
            pausado=pausado,
            risco=state_values.get("risco"),
            score=state_values.get("score"),
            aprovado=state_values.get("aprovado"),
            dados_cliente=state_values.get("dados_mcp"),
            status="concluido",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao retomar análise: {str(e)}"
        )


@app.get("/api/chat/status/{thread_id}", response_model=ChatResponse, tags=["Chat"])
def get_chat_status(thread_id: str):
    """
    Retorna o status atual de uma sessão de análise.
    
    Útil para o frontend verificar periodicamente se uma análise em andamento
    já foi resolvida (polling) ou para recuperar o estado de uma sessão.
    """
    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        state = kyc_graph.get_state(config)
    except Exception:
        raise HTTPException(
            status_code=404,
            detail=f"Sessão '{thread_id}' não encontrada."
        )
    
    from langchain_core.messages import AIMessage as AI
    mensagens = [
        msg.content for msg in state.values.get("messages", [])
        if isinstance(msg, AI)
    ]
    
    pausado = bool(state.next)
    
    return ChatResponse(
        thread_id=thread_id,
        messages=mensagens,
        pausado=pausado,
        risco=state.values.get("risco"),
        score=state.values.get("score"),
        aprovado=state.values.get("aprovado"),
        dados_cliente=state.values.get("dados_mcp"),
        status="pausado_aguardando_analista" if pausado else "concluido",
    )
