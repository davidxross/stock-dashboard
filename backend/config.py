from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str
    finnhub_api_key: str
    ibkr_host: str = "127.0.0.1"
    ibkr_port: int = 4002
    ibkr_client_id: int = 1

    # Semi-auto execution thresholds
    auto_confidence_threshold: float = 0.80
    auto_max_trade_value: float = 1000.0
    auto_max_daily_trades: int = 5

    db_path: str = "broker.db"

    class Config:
        env_file = ".env"


settings = Settings()
