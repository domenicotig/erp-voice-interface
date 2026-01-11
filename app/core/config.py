from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str

    admin_api_key: str = "changeme"
    #model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    #app_env: str = "dev"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"

settings = Settings()
