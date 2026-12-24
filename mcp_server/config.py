from pydantic import SecretStr

from api.config import Settings as DatabaseSettings
from nist_search.config import Settings as SearchSettings


class Settings(SearchSettings):
    mcp_port: int = 8001
    # A login that can only read the NIST passages, which are public. That is why its
    # password can have a default.
    mcp_db_user: str = "mcp_reader"
    mcp_db_password: SecretStr = SecretStr("read-public-nist-text")

    def database_settings(self) -> DatabaseSettings:
        """The app database's address, with this login in place of the app's."""
        return DatabaseSettings(
            app_db_user=self.mcp_db_user, app_db_password=self.mcp_db_password
        )
