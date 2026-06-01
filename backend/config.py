from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 飞书应用配置
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./phishing.db"

    # 服务器
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    BASE_URL: str = "http://localhost:8000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
