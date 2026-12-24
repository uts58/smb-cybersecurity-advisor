from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

from vendor import ConfigError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    api_host: str = "127.0.0.1"
    api_port: int = 8002
    # These defaults reach the Compose PostgreSQL from outside Docker. Compose
    # passes its own containers the values they need.
    app_db_host: str = "localhost"
    app_db_port: int = 5442
    app_db_name: str = "app"
    app_db_user: str = "app"
    # No default: it must be set.
    app_db_password: SecretStr = SecretStr("")
    app_db_sslmode: str = "prefer"

    def database_url(self) -> URL:
        password = self.app_db_password.get_secret_value()
        if not password:
            raise ConfigError(
                "APP_DB_PASSWORD is not set. Add it to .env or your environment "
                "(see .env.example)."
            )
        return URL.create(
            "postgresql+psycopg",
            username=self.app_db_user,
            password=password,
            host=self.app_db_host,
            port=self.app_db_port,
            database=self.app_db_name,
            query={"sslmode": self.app_db_sslmode},
        )
