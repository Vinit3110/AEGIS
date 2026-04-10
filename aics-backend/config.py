"""
AICS Configuration — All environment variables, thresholds, and constants.
Single source of truth for every tunable parameter.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- API Keys ---
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    REDDIT_CLIENT_ID: str = ""
    REDDIT_CLIENT_SECRET: str = ""
    TELEGRAM_API_ID: str = ""
    TELEGRAM_API_HASH: str = ""
    GNEWS_API_KEY: str = ""

    # --- Polling Intervals (seconds) ---
    GDELT_POLL_INTERVAL: int = 300
    RSS_POLL_INTERVAL: int = 300
    CLUSTER_TRIGGER_INTERVAL: int = 120       # 2 min batch

    # --- Thresholds ---
    THREAT_THRESHOLD: float = 0.65
    DEDUP_JACCARD_THRESHOLD: float = 0.7
    DEDUP_COSINE_THRESHOLD: float = 0.92
    DBSCAN_EPS: float = 0.25
    DBSCAN_MIN_SAMPLES: int = 2

    # --- Pipeline ---
    PHASE1_SIGNAL_COUNT: int = 3              # trigger brief after N signals

    # --- Session & Refinement ---
    SESSION_TTL_SECONDS: int = 7200           # 2 hours
    REFINEMENT_INTERVAL: int = 60             # 60 seconds
    MAX_BRIEF_VERSIONS: int = 5               # max versions before forcing new session

    # --- Model ---
    LLM_MAX_RETRIES: int = 3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
