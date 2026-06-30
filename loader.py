"""Funciones para guardar datos procesados en archivos de salida."""

from datetime import datetime
from io import BytesIO
from pathlib import Path
import re

import mysql.connector
import pandas as pd
from mysql.connector import Error
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config import MYSQL_CONFIG, OUTPUT_DIR, get_missing_mysql_credentials


def _validate_dataframe(dataframe: pd.DataFrame) -> None:
    """Valida que se reciba un DataFrame de pandas antes de guardarlo."""
    if dataframe is None:
        raise ValueError("No se recibio un DataFrame para guardar.")

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("El objeto recibido debe ser un DataFrame de pandas.")


def generate_output_filename(extension: str, prefix: str = "archivo_limpio") -> str:
    """Genera un nombre automatico para el archivo de salida."""
    clean_extension = extension.lower().lstrip(".")

    if clean_extension not in {"csv", "xlsx"}:
        raise ValueError("La extension de salida debe ser csv o xlsx.")

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    return f"{prefix}_{timestamp}.{clean_extension}"


def save_to_csv(
    dataframe: pd.DataFrame,
    output_dir: str | Path = OUTPUT_DIR,
    filename: str | None = None,
) -> Path:
    """Guarda el DataFrame limpio como archivo CSV."""
    _validate_dataframe(dataframe)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        filename = generate_output_filename("csv")

    file_path = output_path / filename
    dataframe.to_csv(file_path, index=False, encoding="utf-8-sig")

    return file_path


def dataframe_to_excel_bytes(dataframe: pd.DataFrame) -> bytes:
    """Convierte un DataFrame en un archivo Excel en memoria."""
    _validate_dataframe(dataframe)

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, sheet_name="Datos limpios", index=False)

    return output.getvalue()


def _map_dtype_to_mysql(dtype: object) -> str:
    """Convierte un tipo de dato de pandas a un tipo simple de MySQL."""
    if pd.api.types.is_integer_dtype(dtype):
        return "BIGINT"

    if pd.api.types.is_float_dtype(dtype):
        return "DOUBLE"

    if pd.api.types.is_bool_dtype(dtype):
        return "BOOLEAN"

    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "DATETIME"

    return "TEXT"


def _validate_mysql_identifier(identifier: str, identifier_type: str) -> str:
    """Limpia y valida nombres de tablas y columnas antes de usarlos en SQL."""
    clean_identifier = re.sub(r"\W+", "_", str(identifier).strip())
    clean_identifier = clean_identifier.strip("_").lower()

    if clean_identifier and clean_identifier[0].isdigit():
        clean_identifier = f"tabla_{clean_identifier}"

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", clean_identifier):
        raise ValueError(
            f"El nombre de {identifier_type} no es valido para MySQL: "
            f"{identifier}"
        )

    return clean_identifier


def _create_database_if_not_exists() -> None:
    """Crea la base de datos configurada si todavia no existe."""
    connection_config = MYSQL_CONFIG.copy()
    database_name = _validate_mysql_identifier(
        connection_config.pop("database"),
        "base de datos",
    )

    try:
        connection = mysql.connector.connect(**connection_config)
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database_name}`")
        connection.commit()
    except Error as error:
        raise ConnectionError(f"No se pudo conectar a MySQL: {error}") from error
    finally:
        if "cursor" in locals():
            cursor.close()

        if "connection" in locals() and connection.is_connected():
            connection.close()


def _create_table_if_not_exists(dataframe: pd.DataFrame, table_name: str) -> None:
    """Crea una tabla MySQL usando las columnas y tipos del DataFrame."""
    columns_sql = []
    safe_table_name = _validate_mysql_identifier(table_name, "tabla")

    for column_name, dtype in dataframe.dtypes.items():
        safe_column_name = _validate_mysql_identifier(column_name, "columna")
        mysql_type = _map_dtype_to_mysql(dtype)
        columns_sql.append(f"`{safe_column_name}` {mysql_type}")

    create_table_sql = (
        f"CREATE TABLE IF NOT EXISTS `{safe_table_name}` ("
        f"{', '.join(columns_sql)}"
        ")"
    )

    try:
        connection = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = connection.cursor()
        cursor.execute(create_table_sql)
        connection.commit()
    except Error as error:
        raise ConnectionError(f"No se pudo crear la tabla en MySQL: {error}") from error
    finally:
        if "cursor" in locals():
            cursor.close()

        if "connection" in locals() and connection.is_connected():
            connection.close()


def cargar_a_mysql(dataframe: pd.DataFrame, nombre_tabla: str) -> int:
    """Carga los registros de un DataFrame limpio en una tabla MySQL."""
    _validate_dataframe(dataframe)
    missing_credentials = get_missing_mysql_credentials()

    if missing_credentials:
        raise ValueError(
            "Faltan credenciales MySQL en .env: "
            + ", ".join(missing_credentials)
        )

    if not nombre_tabla or not nombre_tabla.strip():
        raise ValueError("El nombre de la tabla no puede estar vacio.")

    table_name = _validate_mysql_identifier(nombre_tabla, "tabla")

    try:
        _create_database_if_not_exists()
        _create_table_if_not_exists(dataframe, table_name)

        database_url = URL.create(
            drivername="mysql+mysqlconnector",
            username=MYSQL_CONFIG["user"],
            password=MYSQL_CONFIG["password"],
            host=MYSQL_CONFIG["host"],
            port=MYSQL_CONFIG["port"],
            database=MYSQL_CONFIG["database"],
        )
        engine = create_engine(database_url)

        dataframe.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
        )
    except Error as error:
        raise ConnectionError(f"Error de conexion con MySQL: {error}") from error
    except Exception as error:
        raise RuntimeError(f"No se pudieron cargar los datos a MySQL: {error}") from error

    inserted_records = len(dataframe)
    print(f"Registros insertados en MySQL: {inserted_records}")

    return inserted_records


def save_to_excel(
    dataframe: pd.DataFrame,
    output_dir: str | Path = OUTPUT_DIR,
    filename: str | None = None,
) -> Path:
    """Guarda el DataFrame limpio como archivo Excel .xlsx."""
    _validate_dataframe(dataframe)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        filename = generate_output_filename("xlsx")

    file_path = output_path / filename
    dataframe.to_excel(file_path, index=False, engine="openpyxl")

    return file_path
