"""应用配置"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    """应用配置"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    # AI Provider: openai | xiaomi
    ai_provider: str = "xiaomi"
    
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4"
    openai_base_url: str = "https://api.openai.com/v1"
    
    # Xiaomi MiMo
    mimo_api_key: str = ""
    mimo_model: str = "mimo-v2.5-pro"
    mimo_base_url: str = "https://token-plan-cn.xiaomimimo.com/v1"
    
    # 数据路径
    data_path: Path = Path("./data")
    archives_path: Path = Path("./data/archives")
    embeddings_path: Path = Path("./data/embeddings")
    source_archives_path: Path = Path("../四渡赤水史料")
    state_db_path: Path = Path("./data/app_state.db")

    # Hugging Face mirror used by sentence-transformers when model files need
    # to be resolved.  Keep it in the settings model so a documented/local
    # HF_ENDPOINT entry does not make the entire application configuration
    # invalid.
    hf_endpoint: str = ""

    # Administrative write endpoints stay locked until a key is configured.
    admin_api_key: str = ""
    max_upload_size_mb: int = 20

    # AI usage protection. These defaults match the agreed public budget.
    ai_rate_limit_per_minute: int = 10
    ai_daily_request_limit: int = 50
    ai_daily_token_budget: int = 100_000
    ai_monthly_token_budget: int = 1_000_000
    ai_annual_token_budget: int = 10_000_000
    ai_max_output_tokens: int = 1_000
    ai_max_question_chars: int = 2_000
    
    @property
    def data_dir(self) -> Path:
        return self.data_path
    
    # 服务器
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()
