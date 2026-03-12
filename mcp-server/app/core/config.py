from pydantic import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "MCP Production Server"
    VERSION: str = "1.0.0"


settings = Settings()
