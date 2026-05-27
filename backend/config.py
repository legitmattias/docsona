from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service configuration, read from the environment / .env.

    ANTHROPIC_API_KEY is the server fallback key; a per-request BYOK key overrides
    it in the request layer. Keep the real .env out of git.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    ANTHROPIC_API_KEY: str = ""
    GITHUB_TOKEN: str = ""
    LLM_MODEL: str = "anthropic/claude-sonnet-4-6"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 4096
    MAX_FILE_SIZE_BYTES: int = 100_000
    MAX_FILES: int = 50
    # Total source bytes sent to the model. Keeps a large repo well under the
    # model's context window so it generates from a slice instead of erroring.
    MAX_TOTAL_BYTES: int = 500_000
    ALLOW_BYOK: bool = True
    DEBUG: bool = False

    # Security
    # Shared secret required to use the server key. Empty -> server key is never
    # used and only requests bringing their own key (BYOK) are accepted.
    ACCESS_TOKEN: str = ""
    # Comma-separated browser origins allowed to call the API.
    ALLOWED_ORIGINS: str = "http://localhost:8001,http://127.0.0.1:8001"
    # Per-IP requests/minute on the generate endpoint. 0 disables the limit.
    RATE_LIMIT_PER_MINUTE: int = 20

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()
