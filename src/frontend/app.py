"""
src/frontend/app.py
====================
Interface Streamlit para o sistema de KYC e Prevenção à Fraude.

FUNCIONALIDADES:
1. Chat interativo para onboarding bancário.
2. Painel lateral de controle para o analista de risco (Human-in-the-Loop).
3. Exibição em tempo real do status da análise com indicadores visuais.
4. Suporte a múltiplos CPFs de teste mockados.

COMUNICAÇÃO COM A API:
O frontend se comunica com a API FastAPI via HTTP (requests).
A URL da API é configurada via variável de ambiente `API_URL`.
"""

import os
import time
import uuid
import requests
import streamlit as st

# =============================================================================
# CONFIGURAÇÃO DA PÁGINA
# =============================================================================

st.set_page_config(
    page_title="KYC Bancário | Análise de Fraude",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# URL da API FastAPI
API_URL = os.getenv("API_URL", "http://localhost:8000")

# =============================================================================
# CSS CUSTOMIZADO (Design Premium)
# =============================================================================

st.markdown("""
<style>
    /* Importar fonte premium */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Tema global */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Header principal */
    .main-header {
        background: linear-gradient(135deg, #0f1729 0%, #1a2744 50%, #0d1b3e 100%);
        border: 1px solid rgba(99, 179, 237, 0.2);
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
    }

    .main-header h1 {
        color: #e2e8f0;
        font-size: 1.8rem;
        font-weight: 700;
        margin: 0;
        background: linear-gradient(90deg, #63b3ed, #9f7aea);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .main-header p {
        color: #94a3b8;
        font-size: 0.9rem;
        margin: 4px 0 0 0;
    }

    /* Cards de status de risco */
    .risk-card {
        border-radius: 12px;
        padding: 16px 20px;
        margin: 12px 0;
        border-left: 4px solid;
        animation: slideIn 0.3s ease-out;
    }

    @keyframes slideIn {
        from { opacity: 0; transform: translateX(-10px); }
        to { opacity: 1; transform: translateX(0); }
    }

    .risk-baixo {
        background: rgba(16, 185, 129, 0.1);
        border-color: #10b981;
        color: #6ee7b7;
    }

    .risk-medio {
        background: rgba(245, 158, 11, 0.1);
        border-color: #f59e0b;
        color: #fcd34d;
    }

    .risk-alto {
        background: rgba(239, 68, 68, 0.1);
        border-color: #ef4444;
        color: #fca5a5;
    }

    /* Mensagem de chat do usuário */
    .user-message {
        background: linear-gradient(135deg, #2d3a5e, #3a4a78);
        border: 1px solid rgba(99, 179, 237, 0.3);
        border-radius: 12px 12px 4px 12px;
        padding: 12px 16px;
        margin: 8px 0;
        color: #e2e8f0;
        max-width: 80%;
        margin-left: auto;
        font-size: 0.95rem;
    }

    /* Mensagem de chat do assistente */
    .assistant-message {
        background: linear-gradient(135deg, #1e2a3a, #243044);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 4px 12px 12px 12px;
        padding: 12px 16px;
        margin: 8px 0;
        color: #cbd5e1;
        max-width: 85%;
        font-size: 0.9rem;
        line-height: 1.6;
    }

    /* Badge de status */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }

    .badge-pausado {
        background: rgba(245, 158, 11, 0.2);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.4);
        animation: pulse 2s infinite;
    }

    .badge-concluido {
        background: rgba(16, 185, 129, 0.2);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.4);
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.6; }
    }

    /* Painel de aprovação humana */
    .approval-panel {
        background: linear-gradient(135deg, #1c1f2e, #252a3d);
        border: 1px solid rgba(245, 158, 11, 0.4);
        border-radius: 16px;
        padding: 20px;
        margin: 16px 0;
        box-shadow: 0 0 20px rgba(245, 158, 11, 0.1);
    }

    .approval-panel h3 {
        color: #fbbf24;
        font-size: 1rem;
        font-weight: 600;
        margin: 0 0 12px 0;
    }

    /* Score display */
    .score-display {
        text-align: center;
        padding: 12px;
        border-radius: 12px;
        background: rgba(255,255,255,0.05);
        margin: 8px 0;
    }

    .score-number {
        font-size: 2.5rem;
        font-weight: 700;
        line-height: 1;
    }

    .score-label {
        font-size: 0.75rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-top: 4px;
    }

    /* Botões de aprovação */
    .stButton > button {
        width: 100%;
        border-radius: 10px;
        font-weight: 600;
        font-size: 0.9rem;
        padding: 10px 20px;
        transition: all 0.2s ease;
    }

    /* Linha divisória customizada */
    .divider {
        border: none;
        border-top: 1px solid rgba(255,255,255,0.08);
        margin: 16px 0;
    }

    /* Info box */
    .info-box {
        background: rgba(99, 179, 237, 0.08);
        border: 1px solid rgba(99, 179, 237, 0.2);
        border-radius: 10px;
        padding: 12px 16px;
        color: #93c5fd;
        font-size: 0.85rem;
        line-height: 1.5;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f1729 0%, #141d35 100%);
        border-right: 1px solid rgba(255,255,255,0.06);
    }

    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# =============================================================================
# ESTADO DA SESSÃO (Session State)
# =============================================================================

def init_session_state():
    """Inicializa as variáveis de estado da sessão Streamlit."""
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []  # Lista de dict {role, content}
    if "pausado" not in st.session_state:
        st.session_state.pausado = False
    if "analise_dados" not in st.session_state:
        st.session_state.analise_dados = {}
    if "analise_concluida" not in st.session_state:
        st.session_state.analise_concluida = False
    if "aguardando_resposta" not in st.session_state:
        st.session_state.aguardando_resposta = False


init_session_state()


# =============================================================================
# FUNÇÕES DE COMUNICAÇÃO COM A API
# =============================================================================

def api_start_chat(message: str, thread_id: str) -> dict:
    """Envia uma mensagem para a API e retorna a resposta."""
    try:
        response = requests.post(
            f"{API_URL}/api/chat/start",
            json={"message": message, "thread_id": thread_id},
            timeout=120,  # LLMs podem demorar para responder
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Não foi possível conectar à API em {API_URL}. Verifique se o backend está rodando."}
    except requests.exceptions.Timeout:
        return {"error": "A requisição expirou. O LLM está demorando muito para responder."}
    except Exception as e:
        return {"error": str(e)}


def api_resume_chat(thread_id: str, aprovado: bool, analista: str = "Analista") -> dict:
    """Retoma um chat pausado com a decisão do analista."""
    try:
        response = requests.post(
            f"{API_URL}/api/chat/resume",
            json={"thread_id": thread_id, "aprovado": aprovado, "analista": analista},
            timeout=120,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Não foi possível conectar à API em {API_URL}."}
    except Exception as e:
        return {"error": str(e)}


def api_check_health() -> bool:
    """Verifica se a API está online."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


# =============================================================================
# COMPONENTES DE UI
# =============================================================================

def render_header():
    """Renderiza o cabeçalho principal da aplicação."""
    st.markdown("""
    <div class="main-header">
        <h1>🏦 Sistema de KYC & Análise de Fraude</h1>
        <p>Prevenção à Fraude com Agentes de IA — LangGraph + Gemini + MCP</p>
    </div>
    """, unsafe_allow_html=True)


def render_chat_message(role: str, content: str):
    """Renderiza uma mensagem no chat com estilo visual."""
    if role == "user":
        st.markdown(f'<div class="user-message">👤 {content}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="assistant-message">🤖 {content}</div>', unsafe_allow_html=True)


def render_sidebar():
    """Renderiza o painel lateral com informações e controles."""
    with st.sidebar:
        # Logo e título
        st.markdown("## 🛡️ Painel de Controle")
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # Status da API
        api_online = api_check_health()
        if api_online:
            st.markdown("🟢 **API Online**")
        else:
            st.markdown("🔴 **API Offline**")
            st.markdown(f'<div class="info-box">⚠️ Conecte à API em:<br><code>{API_URL}</code></div>', unsafe_allow_html=True)
        
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # Sessão atual
        st.markdown("**📋 Sessão Atual**")
        st.code(st.session_state.thread_id[:18] + "...", language=None)
        
        # Botão de nova sessão
        if st.button("🔄 Nova Análise", key="btn_nova_sessao", use_container_width=True):
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.chat_history = []
            st.session_state.pausado = False
            st.session_state.analise_dados = {}
            st.session_state.analise_concluida = False
            st.session_state.aguardando_resposta = False
            st.rerun()
        
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # CPFs de Teste
        st.markdown("**🧪 CPFs de Teste**")
        st.markdown("""
        <div class="info-box">
        🟢 <b>Score Alto (820)</b><br>
        <code>987.654.321-00</code><br>
        → Aprovação Automática<br><br>
        🟡 <b>Score Médio (550)</b><br>
        <code>123.456.789-00</code><br>
        → Revisão Humana<br><br>
        🔴 <b>Score Baixo (320)</b><br>
        <code>111.222.333-44</code><br>
        → Recusa Automática
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # Painel Human-in-the-Loop
        if st.session_state.pausado and not st.session_state.analise_concluida:
            render_approval_panel()
        
        # Dados da análise
        if st.session_state.analise_dados:
            render_analysis_data()


def render_approval_panel():
    """Renderiza o painel de aprovação humana no sidebar."""
    st.markdown("""
    <div class="approval-panel">
        <h3>⏸️ AGUARDANDO REVISÃO HUMANA</h3>
    </div>
    """, unsafe_allow_html=True)
    
    dados = st.session_state.analise_dados
    score = dados.get("score", 0)
    
    # Exibe o score
    st.markdown(f"""
    <div class="score-display">
        <div class="score-number" style="color: #f59e0b;">{score}</div>
        <div class="score-label">Score de Crédito</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Dados do cliente
    cliente = dados.get("dados_cliente", {})
    if cliente:
        st.markdown(f"**Cliente:** {cliente.get('nome', 'N/A')}")
        divergencias = cliente.get("divergencias", [])
        if divergencias:
            st.markdown("**Divergências:**")
            for div in divergencias:
                st.markdown(f"- ⚠️ {div}")
    
    st.markdown("---")
    st.markdown("**Decisão do Analista:**")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button(
            "✅ APROVAR",
            key="btn_aprovar",
            use_container_width=True,
            type="primary",
        ):
            _submit_human_decision(aprovado=True)
    
    with col2:
        if st.button(
            "❌ RECUSAR",
            key="btn_recusar",
            use_container_width=True,
            type="secondary",
        ):
            _submit_human_decision(aprovado=False)


def _submit_human_decision(aprovado: bool):
    """Processa e envia a decisão do analista para a API."""
    with st.spinner("Processando decisão..."):
        result = api_resume_chat(
            thread_id=st.session_state.thread_id,
            aprovado=aprovado,
        )
    
    if "error" in result:
        st.error(f"Erro: {result['error']}")
        return
    
    # Adiciona as novas mensagens ao histórico
    for msg in result.get("messages", []):
        # Verifica se a mensagem já está no histórico para evitar duplicatas
        msgs_existentes = [m["content"] for m in st.session_state.chat_history]
        if msg not in msgs_existentes:
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": msg
            })
    
    st.session_state.pausado = False
    st.session_state.analise_concluida = True
    st.session_state.analise_dados.update({
        "aprovado": result.get("aprovado"),
    })
    st.rerun()


def render_analysis_data():
    """Renderiza o card de dados da análise atual."""
    dados = st.session_state.analise_dados
    risco = dados.get("risco", "")
    
    if not risco or risco == "invalido":
        return
    
    risco_map = {
        "baixo": ("🟢", "#10b981", "RISCO BAIXO"),
        "medio": ("🟡", "#f59e0b", "RISCO MÉDIO"),
        "alto": ("🔴", "#ef4444", "RISCO ALTO"),
    }
    
    icon, color, label = risco_map.get(risco, ("⚪", "#6b7280", "DESCONHECIDO"))
    
    st.markdown("**📊 Resultado da Análise:**")
    st.markdown(f"""
    <div class="score-display">
        <div class="score-number" style="color: {color};">{dados.get('score', 0)}</div>
        <div class="score-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)
    
    aprovado = dados.get("aprovado")
    if aprovado is True:
        st.success("✅ APROVADO")
    elif aprovado is False and not st.session_state.pausado:
        st.error("❌ RECUSADO")


# =============================================================================
# LÓGICA PRINCIPAL DO CHAT
# =============================================================================

def process_user_input(user_message: str):
    """Processa a entrada do usuário e obtém a resposta da API."""
    # Adiciona a mensagem do usuário ao histórico
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_message
    })
    
    st.session_state.aguardando_resposta = True
    
    # Chama a API
    with st.spinner("🔍 Analisando... Consultando base de dados e políticas de compliance..."):
        result = api_start_chat(
            message=user_message,
            thread_id=st.session_state.thread_id,
        )
    
    st.session_state.aguardando_resposta = False
    
    if "error" in result:
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": f"⚠️ Erro de conexão: {result['error']}"
        })
        return
    
    # Adiciona as mensagens da resposta ao histórico
    for msg in result.get("messages", []):
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": msg
        })
    
    # Atualiza o estado da sessão
    st.session_state.pausado = result.get("pausado", False)
    st.session_state.analise_dados = {
        "risco": result.get("risco"),
        "score": result.get("score"),
        "aprovado": result.get("aprovado"),
        "dados_cliente": result.get("dados_cliente"),
    }


# =============================================================================
# RENDERIZAÇÃO PRINCIPAL
# =============================================================================

def main():
    """Função principal de renderização do app Streamlit."""
    render_header()
    render_sidebar()
    
    # Layout principal: chat + info
    col_chat, col_info = st.columns([3, 1])
    
    with col_chat:
        # Área de histórico do chat
        st.markdown("### 💬 Chat de Análise")
        
        # Mensagem de boas-vindas se o chat estiver vazio
        if not st.session_state.chat_history:
            st.markdown("""
            <div class="assistant-message">
                🤖 Olá! Sou o Assistente de Análise de Crédito e KYC do Banco Digital Seguro.<br><br>
                Para iniciar uma análise, informe o CPF do cliente. Por exemplo:<br>
                <em>"Quero analisar o crédito do CPF 123.456.789-00 para abertura de conta."</em><br><br>
                💡 <b>Dica:</b> Use os CPFs de teste na barra lateral para ver os diferentes fluxos!
            </div>
            """, unsafe_allow_html=True)
        
        # Renderiza o histórico de mensagens
        for msg in st.session_state.chat_history:
            render_chat_message(msg["role"], msg["content"])
        
        # Indicador de status quando pausado
        if st.session_state.pausado and not st.session_state.analise_concluida:
            st.markdown("""
            <div style="text-align: center; padding: 12px;">
                <span class="status-badge badge-pausado">⏸️ Aguardando Decisão do Analista</span>
            </div>
            """, unsafe_allow_html=True)
            st.info("👈 Use o painel lateral para **Aprovar** ou **Recusar** o onboarding.")
        
        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        
        # Input do usuário
        with st.form(key="chat_form", clear_on_submit=True):
            user_input = st.text_input(
                "Sua mensagem:",
                placeholder="Ex: Analise o CPF 123.456.789-00 para onboarding...",
                label_visibility="collapsed",
                disabled=st.session_state.pausado or st.session_state.aguardando_resposta,
            )
            
            col_btn, col_tip = st.columns([1, 3])
            with col_btn:
                submitted = st.form_submit_button(
                    "Enviar 📤",
                    use_container_width=True,
                    disabled=st.session_state.pausado or st.session_state.aguardando_resposta,
                )
            with col_tip:
                if st.session_state.pausado:
                    st.markdown("🔒 *Chat bloqueado: aguardando decisão do analista no painel lateral.*")
        
        if submitted and user_input.strip():
            process_user_input(user_input.strip())
            st.rerun()
    
    with col_info:
        # Painel informativo lateral direito
        st.markdown("### 📖 Sobre")
        st.markdown("""
        <div class="info-box">
            <b>Stack Tecnológico:</b><br>
            🧠 LangGraph (StateGraph)<br>
            🤖 Gemini 1.5 Flash<br>
            🔧 MCP (Model Context Protocol)<br>
            📚 RAG (Compliance Docs)<br>
            🔍 LangFuse (Observability)<br>
            ⚡ FastAPI + Streamlit
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 🔄 Fluxo do Grafo")
        st.markdown("""
        <div class="info-box">
            1️⃣ <b>Guardrail</b><br>
            → Valida intenção e CPF<br><br>
            2️⃣ <b>RAG Simulator</b><br>
            → Carrega políticas<br><br>
            3️⃣ <b>MCP Investigador</b><br>
            → Consulta score<br><br>
            4️⃣ <b>Orquestrador</b><br>
            → Classifica risco<br><br>
            5️⃣ <b>Human-in-the-Loop</b><br>
            → (Risco Médio apenas)<br><br>
            ✅ <b>Resultado Final</b>
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
