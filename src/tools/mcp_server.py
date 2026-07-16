"""
src/tools/mcp_server.py
=======================
Servidor MCP (Model Context Protocol) para consulta de CPF.

Este módulo implementa um servidor MCP standalone que expõe ferramentas
para o agente investigador. O servidor é iniciado como um processo separado
e se comunica via stdio (entrada/saída padrão), seguindo o protocolo MCP.

Por que MCP?
- Isola a lógica das ferramentas do grafo principal.
- Permite substituir o mock por uma API real de bureaus de crédito
  (Serasa, SPC, etc.) sem alterar o grafo de agentes.
- Segue o padrão open source do Anthropic Model Context Protocol.

Como executar standalone para testes:
    python -m src.tools.mcp_server
"""

import json
import sys
from typing import Any

import mcp.server.stdio
import mcp.types as types
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions

# =============================================================================
# BANCO DE DADOS MOCKADO DE CPFs
# =============================================================================
# Em produção, este dicionário seria substituído por chamadas a APIs reais de
# bureaus de crédito como Serasa Experian, SPC Brasil ou Boa Vista SCPC.
CPF_DATABASE: dict[str, dict[str, Any]] = {
    # Risco Médio: requer revisão humana (Human-in-the-Loop)
    "123.456.789-00": {
        "score": 550,
        "nome": "Maria da Silva Santos",
        "status": "regular",
        "divergencias": ["CEP não confere com endereço declarado"],
        "dividas_ativas": 0,
        "renda_declarada": 3500.00,
    },
    # Risco Baixo: aprovação automática
    "987.654.321-00": {
        "score": 820,
        "nome": "João Carlos Oliveira",
        "status": "regular",
        "divergencias": [],
        "dividas_ativas": 0,
        "renda_declarada": 8000.00,
    },
    # Risco Alto: recusa imediata
    "111.222.333-44": {
        "score": 320,
        "nome": "Pedro Almeida Costa",
        "status": "irregular",
        "divergencias": ["Nome diverge do cadastro federal", "Dívidas ativas encontradas"],
        "dividas_ativas": 3,
        "renda_declarada": 1200.00,
    },
}

# CPF padrão retornado quando o CPF não está no banco de dados mockado
DEFAULT_CPF_RESPONSE: dict[str, Any] = {
    "score": 550,
    "nome": "Cliente Não Identificado",
    "status": "pendente_verificacao",
    "divergencias": ["CPF não encontrado na base de dados interna"],
    "dividas_ativas": 0,
    "renda_declarada": 0.0,
}

# =============================================================================
# INICIALIZAÇÃO DO SERVIDOR MCP
# =============================================================================
server = Server("kyc-investigador-mcp")


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """
    Lista todas as ferramentas disponíveis neste servidor MCP.
    
    O protocolo MCP requer que o servidor anuncie suas capacidades quando
    consultado pelo cliente. Esta função retorna os metadados das ferramentas.
    """
    return [
        types.Tool(
            name="consultar_cpf",
            description=(
                "Consulta informações de crédito e cadastrais de um CPF no "
                "sistema de análise de risco do banco. Retorna o score de crédito, "
                "status cadastral e eventuais divergências encontradas."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "cpf": {
                        "type": "string",
                        "description": "CPF do cliente a ser consultado, no formato XXX.XXX.XXX-XX",
                    }
                },
                "required": ["cpf"],
            },
        ),
        types.Tool(
            name="verificar_documentos",
            description=(
                "Verifica se os documentos de identidade (RG, CNH) de um CPF "
                "estão válidos e sem irregularidades nos sistemas governamentais."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "cpf": {
                        "type": "string",
                        "description": "CPF do cliente, no formato XXX.XXX.XXX-XX",
                    },
                    "tipo_documento": {
                        "type": "string",
                        "description": "Tipo do documento: 'rg' ou 'cnh'",
                        "enum": ["rg", "cnh"],
                    },
                },
                "required": ["cpf", "tipo_documento"],
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict[str, Any] | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """
    Executa a ferramenta solicitada pelo cliente MCP.
    
    Este handler recebe o nome da ferramenta e seus argumentos, executa a
    lógica correspondente e retorna o resultado como conteúdo de texto JSON.
    """
    if arguments is None:
        arguments = {}

    if name == "consultar_cpf":
        cpf = arguments.get("cpf", "").strip()
        resultado = CPF_DATABASE.get(cpf, DEFAULT_CPF_RESPONSE.copy())
        
        # Adiciona o CPF consultado à resposta para rastreabilidade
        resultado_com_cpf = {"cpf_consultado": cpf, **resultado}
        
        return [
            types.TextContent(
                type="text",
                text=json.dumps(resultado_com_cpf, ensure_ascii=False, indent=2),
            )
        ]

    elif name == "verificar_documentos":
        cpf = arguments.get("cpf", "").strip()
        tipo_doc = arguments.get("tipo_documento", "rg")
        
        # Mock: documentos válidos para CPFs conhecidos, inválido para outros
        cpf_valido = cpf in CPF_DATABASE
        cliente = CPF_DATABASE.get(cpf, {})
        
        resultado = {
            "cpf_consultado": cpf,
            "tipo_documento": tipo_doc,
            "documento_valido": cpf_valido and cliente.get("status") == "regular",
            "irregularidades": [] if cpf_valido else ["Documento não encontrado na base federal"],
        }
        
        return [
            types.TextContent(
                type="text",
                text=json.dumps(resultado, ensure_ascii=False, indent=2),
            )
        ]

    else:
        raise ValueError(f"Ferramenta desconhecida: {name}")


# =============================================================================
# PONTO DE ENTRADA DO SERVIDOR
# =============================================================================
async def run_server() -> None:
    """Inicializa e executa o servidor MCP via stdio."""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="kyc-investigador-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_server())
