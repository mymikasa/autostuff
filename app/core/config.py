from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    GITHUB_TOKEN: str = ""
    GITHUB_WEBHOOK_SECRET: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo"
    ANTHROPIC_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = "sk-87de4786130c471496f158d94c34c152"
    LLM_PROVIDER: str = "deepseek"
    LLM_MODEL: str = "deepseek-chat"
    OPENVIKING_DATA_PATH: str = "./data/openviking"
    REPOS_BASE_PATH: str = "/data/repos"
    MAX_FILES_TO_REVIEW: int = 30

    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env.example", extra="ignore")

settings = Settings()
