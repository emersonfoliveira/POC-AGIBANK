"""
src/core/config.py
==================
Módulo central de configuração da aplicação.

Utiliza `pydantic-settings` para carregar as variáveis de ambiente do arquivo
.env de forma tipada e validada. Centralizar as configurações aqui evita
"magic strings" espalhadas pelo código e facilita a testabilidade.
"""

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# Diretório raiz do projeto (dois níveis acima de src/core/)
PROJECT_ROOT = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    """
    Configurações globais da aplicação carregadas a partir do arquivo .env.
    
    O `model_config` instrui o pydantic-settings a ler o arquivo .env na raiz
    do projeto. Campos com valores padrão não são obrigatórios no .env.
    """

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",  # Ignora variáveis extras no .env que não estão mapeadas aqui
    )

    # -------------------------------------------------------------------------
    # LLM - Google Gemini
    # -------------------------------------------------------------------------
    google_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"

    # -------------------------------------------------------------------------
    # Observabilidade - LangFuse
    # -------------------------------------------------------------------------
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # -------------------------------------------------------------------------
    # Aplicação
    # -------------------------------------------------------------------------
    app_env: str = "development"
    log_level: str = "INFO"

    # Porta que a API FastAPI vai escutar
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # -------------------------------------------------------------------------
    # Caminhos de arquivos
    # -------------------------------------------------------------------------
    @property
    def docs_dir(self) -> Path:
        """Retorna o caminho absoluto para o diretório de documentos de compliance."""
        return PROJECT_ROOT / "docs"

    @property
    def compliance_rules_path(self) -> Path:
        """Retorna o caminho absoluto para o arquivo de regras de compliance."""
        return self.docs_dir / "compliance_rules.txt"


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna a instância singleton das configurações.
    
    O decorador `@lru_cache()` garante que o arquivo .env seja lido apenas
    uma vez durante o ciclo de vida da aplicação, melhorando a performance.
    """
    return Settings()


# Instância global de configurações para fácil importação
settings = get_settings()
