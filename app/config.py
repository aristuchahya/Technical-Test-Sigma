"""Application configuration loaded from YAML and environment variables."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "configs"


def _load_yaml(filename: str) -> dict[str, Any]:
    """Load a YAML config file, substituting environment variables."""
    path = CONFIG_DIR / filename
    if not path.exists():
        return {}

    with open(path) as f:
        raw = f.read()

    # Simple env var substitution: ${VAR:-default}
    for key, value in os.environ.items():
        raw = raw.replace(f"${{{key}}}", value)

    # Handle ${VAR:-default} pattern
    import re

    def env_sub(match: re.Match) -> str:
        var = match.group(1)
        default = match.group(2) or ""
        return os.getenv(var, default)

    raw = re.sub(r"\$\{(\w+):?-?(.*?)\}", env_sub, raw)

    return yaml.safe_load(raw) or {}


class DatabaseConfig:
    """PostgreSQL connection settings."""

    def __init__(self, cfg: dict[str, Any] | None = None) -> None:
        cfg = cfg or {}
        pg = cfg.get("postgres", {})

        self.host: str = pg.get("host", "localhost")
        self.port: int = int(pg.get("port", 5432))
        self.database: str = pg.get("database", "epc_dw")
        self.username: str = pg.get("username", "etl_user")
        self.password: str = pg.get("password", "")
        self.schema: str = pg.get("schema", "epc_dw")

        pool = pg.get("pool", {})
        self.pool_min_size: int = int(pool.get("min_size", 2))
        self.pool_max_size: int = int(pool.get("max_size", 10))
        self.pool_timeout: int = int(pool.get("timeout", 30))

        batch = pg.get("batch", {})
        self.batch_chunk_size: int = int(batch.get("chunk_size", 10000))

    @property
    def connection_string(self) -> str:
        return (
            f"postgresql+psycopg://{self.username}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
        )


class AppConfig:
    """Central application configuration."""

    def __init__(self) -> None:
        self.database = DatabaseConfig(_load_yaml("database.yaml"))
        self.airflow = _load_yaml("airflow.yaml")
        self.logging = _load_yaml("logging.yaml")
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"


config = AppConfig()
