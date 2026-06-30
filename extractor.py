"""Funciones para extraer datos desde archivos CSV y Excel."""

from pathlib import Path

import pandas as pd
from pandas.errors import EmptyDataError, ParserError


SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}


def _validate_file_path(file_path: str | Path) -> Path:
    """Valida que el archivo exista y tenga un formato soportado."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"El archivo no existe: {path}")

    if not path.is_file():
        raise ValueError(f"La ruta indicada no es un archivo valido: {path}")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Formato no valido. Solo se permiten archivos CSV (.csv) "
            f"o Excel (.xlsx). Archivo recibido: {path.name}"
        )

    return path


def _validate_dataframe(dataframe: pd.DataFrame, file_path: Path) -> pd.DataFrame:
    """Verifica que el DataFrame tenga datos antes de retornarlo."""
    if dataframe.empty:
        raise ValueError(f"El archivo esta vacio o no contiene filas de datos: {file_path}")

    return dataframe


def _validate_file_extension(filename: str) -> str:
    """Valida la extension de un archivo y retorna la extension normalizada."""
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Formato no valido. Solo se permiten archivos CSV (.csv) "
            f"o Excel (.xlsx). Archivo recibido: {filename}"
        )

    return extension


def read_csv_file(file_path: str | Path) -> pd.DataFrame:
    """Lee un archivo CSV y retorna su contenido como DataFrame."""
    path = _validate_file_path(file_path)

    if path.suffix.lower() != ".csv":
        raise ValueError(f"El archivo no es CSV: {path.name}")

    try:
        dataframe = pd.read_csv(path)
    except EmptyDataError as error:
        raise ValueError(f"El archivo CSV esta vacio: {path}") from error
    except ParserError as error:
        raise ValueError(f"No se pudo interpretar el archivo CSV: {path}") from error
    except UnicodeDecodeError as error:
        raise ValueError(f"No se pudo leer el CSV por un problema de codificacion: {path}") from error

    return _validate_dataframe(dataframe, path)


def read_excel_file(file_path: str | Path) -> pd.DataFrame:
    """Lee un archivo Excel .xlsx y retorna su contenido como DataFrame."""
    path = _validate_file_path(file_path)

    if path.suffix.lower() != ".xlsx":
        raise ValueError(f"El archivo no es Excel .xlsx: {path.name}")

    try:
        dataframe = pd.read_excel(path, engine="openpyxl")
    except ValueError as error:
        raise ValueError(f"No se pudo leer el archivo Excel: {path}") from error
    except OSError as error:
        raise ValueError(f"No se pudo abrir el archivo Excel: {path}") from error

    return _validate_dataframe(dataframe, path)


def load_file(file_path: str | Path) -> pd.DataFrame:
    """Detecta automaticamente el formato del archivo y lo carga como DataFrame."""
    path = _validate_file_path(file_path)
    extension = path.suffix.lower()

    # Se delega la lectura a la funcion especializada segun la extension.
    if extension == ".csv":
        return read_csv_file(path)

    if extension == ".xlsx":
        return read_excel_file(path)

    raise ValueError(f"Formato no valido para el archivo: {path.name}")


def load_file_object(file_object, filename: str) -> pd.DataFrame:
    """Lee un archivo en memoria, como los cargados desde Streamlit."""
    extension = _validate_file_extension(filename)

    try:
        if hasattr(file_object, "seek"):
            file_object.seek(0)

        if extension == ".csv":
            dataframe = pd.read_csv(file_object)
        else:
            dataframe = pd.read_excel(file_object, engine="openpyxl")
    except EmptyDataError as error:
        raise ValueError(f"El archivo esta vacio: {filename}") from error
    except ParserError as error:
        raise ValueError(f"No se pudo interpretar el archivo CSV: {filename}") from error
    except UnicodeDecodeError as error:
        raise ValueError(
            f"No se pudo leer el archivo por un problema de codificacion: {filename}"
        ) from error
    except ValueError as error:
        raise ValueError(f"No se pudo leer el archivo: {filename}") from error

    return _validate_dataframe(dataframe, Path(filename))
