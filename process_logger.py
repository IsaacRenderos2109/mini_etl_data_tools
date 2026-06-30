"""Registro de logs e historial de procesos ETL."""

from datetime import datetime
from pathlib import Path

import pandas as pd

from config import LOGS_DIR


HISTORY_COLUMNS = [
    "fecha_hora",
    "nombre_archivo",
    "filas_originales",
    "columnas_originales",
    "filas_limpias",
    "duplicados_detectados",
    "errores_detectados",
    "archivo_limpio_generado",
    "reporte_generado",
    "carga_mysql",
    "nombre_tabla_mysql",
]


def get_history_path() -> Path:
    """Retorna la ruta del historial general."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return LOGS_DIR / "historial_procesos.csv"


def read_process_history() -> pd.DataFrame:
    """Lee el historial de procesos si existe."""
    history_path = get_history_path()

    if not history_path.exists():
        return pd.DataFrame(columns=HISTORY_COLUMNS)

    return pd.read_csv(history_path)


def register_process_log(process_info: dict) -> Path:
    """Guarda un log individual y actualiza el historial general."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = LOGS_DIR / f"proceso_{timestamp}.log"

    log_lines = [f"{key}: {value}" for key, value in process_info.items()]
    log_path.write_text("\n".join(log_lines), encoding="utf-8")

    history_row = {column: process_info.get(column, "") for column in HISTORY_COLUMNS}
    history_dataframe = read_process_history()
    history_dataframe = pd.concat(
        [history_dataframe, pd.DataFrame([history_row])],
        ignore_index=True,
    )
    history_dataframe.to_csv(get_history_path(), index=False, encoding="utf-8-sig")

    return log_path


def dataframe_to_csv_bytes(dataframe: pd.DataFrame) -> bytes:
    """Convierte un DataFrame a CSV en memoria."""
    return dataframe.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
