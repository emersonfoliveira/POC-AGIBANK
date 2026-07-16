"""
src/agents/state.py
===================
Definição do estado compartilhado do grafo LangGraph.

O `GraphState` é um TypedDict que serve como "memória de trabalho" do agente.
Todos os nós do grafo leem e escrevem neste estado, e o LangGraph garante
a imutabilidade e o versionamento entre as etapas.

Por que TypedDict e não uma dataclass ou Pydantic?
- LangGraph tem integração nativa com TypedDict.
- Permite anotações de tipo claras sem overhead de validação em runtime.
- A chave `messages` usa o tipo especial `Annotated` com `add_messages`
  para que o LangGraph saiba como fazer o merge correto do histórico.
"""

from typing import Annotated, Any, Optional
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    """
    Estado compartilhado do grafo de Prevenção à Fraude e KYC.

    Campos:
        messages: Histórico de mensagens da conversa. O tipo Annotated com
                  `add_messages` instrui o LangGraph a ACRESCENTAR novas
                  mensagens ao histórico em vez de sobrescrever a lista inteira.
                  Isto é fundamental para manter o contexto da conversa.

        cpf_analise: CPF extraído da mensagem do usuário que será investigado.
                     Inicia como string vazia e é preenchido pelo guardrail.

        score: Pontuação de crédito retornada pelo servidor MCP após a
               consulta ao CPF. Inicia como 0.

        risco: Classificação de risco determinada pelo orquestrador com base
               nas políticas do RAG: "baixo", "medio" ou "alto".

        aprovado: Resultado final da análise. True para aprovado, False para
                  recusado. Definido automaticamente ou pelo analista humano.

        dados_mcp: Dados brutos retornados pelo servidor MCP (divergências,
                   nome, etc.) para contextualizar as decisões.

        politicas_compliance: Texto das políticas de compliance lido pelo RAG
                              para embasar as decisões do orquestrador.

        decisao_humana: Armazena a decisão do analista humano quando o fluxo
                        é pausado para Human-in-the-Loop. None indica que
                        a decisão ainda não foi tomada.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    cpf_analise: str
    score: int
    risco: str
    aprovado: bool
    dados_mcp: Optional[dict[str, Any]]
    politicas_compliance: str
    decisao_humana: Optional[bool]
