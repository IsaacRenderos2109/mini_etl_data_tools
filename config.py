"""Configuracion general del proyecto."""

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INPUT_DIR = DATA_DIR / "entrada"
OUTPUT_DIR = DATA_DIR / "salida"
LOGS_DIR = BASE_DIR / "logs"
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "etl_database")
MYSQL_PORT_NUMBER = int(MYSQL_PORT) if MYSQL_PORT.isdigit() else 3306

MYSQL_CONFIG = {
    "host": MYSQL_HOST,
    "port": MYSQL_PORT_NUMBER,
    "user": MYSQL_USER,
    "password": MYSQL_PASSWORD,
    "database": MYSQL_DATABASE,
}


def get_missing_mysql_credentials() -> list[str]:
    """Retorna variables MySQL faltantes o vacias."""
    required_values = {
        "MYSQL_HOST": MYSQL_HOST,
        "MYSQL_PORT": MYSQL_PORT,
        "MYSQL_USER": MYSQL_USER,
        "MYSQL_PASSWORD": MYSQL_PASSWORD,
        "MYSQL_DATABASE": MYSQL_DATABASE,
    }
    return [key for key, value in required_values.items() if not value]


def env_file_exists() -> bool:
    """Indica si existe el archivo .env local."""
    return ENV_PATH.exists()
