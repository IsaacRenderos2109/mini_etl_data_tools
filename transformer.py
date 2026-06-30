"""Funciones para aplicar limpieza basica a un DataFrame."""

import re
import unicodedata

import pandas as pd


def normalize_column_name(column_name: str) -> str:
    """Normaliza un nombre de columna para facilitar su uso en Python."""
    normalized_name = str(column_name).strip().lower()

    # Quita tildes y otros acentos sin perder las letras base.
    normalized_name = unicodedata.normalize("NFKD", normalized_name)
    normalized_name = "".join(
        character
        for character in normalized_name
        if not unicodedata.combining(character)
    )

    # Convierte grupos de espacios en guion bajo y elimina caracteres especiales.
    normalized_name = re.sub(r"\s+", "_", normalized_name)
    normalized_name = re.sub(r"[^a-z0-9_]", "", normalized_name)
    normalized_name = re.sub(r"_+", "_", normalized_name).strip("_")

    return normalized_name or "columna"


def normalize_column_names(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Normaliza todos los nombres de columnas y evita nombres repetidos."""
    cleaned_dataframe = dataframe.copy()
    column_counts: dict[str, int] = {}
    normalized_columns = []

    for column in cleaned_dataframe.columns:
        normalized_column = normalize_column_name(column)
        column_counts[normalized_column] = column_counts.get(normalized_column, 0) + 1

        if column_counts[normalized_column] > 1:
            normalized_column = f"{normalized_column}_{column_counts[normalized_column]}"

        normalized_columns.append(normalized_column)

    cleaned_dataframe.columns = normalized_columns
    return cleaned_dataframe


def remove_empty_rows(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Elimina filas donde todos los valores estan vacios."""
    return dataframe.dropna(how="all")


def remove_duplicates(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Elimina filas duplicadas del DataFrame."""
    return dataframe.drop_duplicates()


def strip_text_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Quita espacios al inicio y final en columnas de texto."""
    cleaned_dataframe = dataframe.copy()
    text_columns = cleaned_dataframe.select_dtypes(include=["object", "string"]).columns

    for column in text_columns:
        cleaned_dataframe[column] = cleaned_dataframe[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    return cleaned_dataframe


def convert_numeric_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Convierte columnas numericas escritas como texto cuando sea posible."""
    cleaned_dataframe = dataframe.copy()
    text_columns = cleaned_dataframe.select_dtypes(include=["object", "string"]).columns

    for column in text_columns:
        series = cleaned_dataframe[column]
        non_empty_values = series.dropna()

        if non_empty_values.empty:
            continue

        # Retira simbolos comunes en importes o numeros: $, comas y espacios.
        normalized_series = series.astype("string").str.replace(
            r"[$,\s]", "", regex=True
        )
        converted_series = pd.to_numeric(normalized_series, errors="coerce")

        if converted_series.notna().sum() == non_empty_values.shape[0]:
            cleaned_dataframe[column] = converted_series

    return cleaned_dataframe


def convert_date_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Convierte columnas de texto a fecha cuando la mayoria de valores encaja."""
    cleaned_dataframe = dataframe.copy()
    text_columns = cleaned_dataframe.select_dtypes(include=["object", "string"]).columns

    for column in text_columns:
        series = cleaned_dataframe[column]
        non_empty_values = series.dropna()

        if non_empty_values.empty:
            continue

        converted_series = pd.to_datetime(
            series,
            errors="coerce",
            dayfirst=True,
            format="mixed",
        )
        conversion_rate = converted_series.notna().sum() / non_empty_values.shape[0]

        # Se usa un umbral alto para evitar convertir columnas de texto por accidente.
        if conversion_rate >= 0.8:
            cleaned_dataframe[column] = converted_series

    return cleaned_dataframe


def clean_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Aplica el flujo completo de limpieza basica al DataFrame."""
    if dataframe is None:
        raise ValueError("No se recibio un DataFrame para limpiar.")

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("El objeto recibido debe ser un DataFrame de pandas.")

    cleaned_dataframe = normalize_column_names(dataframe)
    cleaned_dataframe = remove_empty_rows(cleaned_dataframe)
    cleaned_dataframe = remove_duplicates(cleaned_dataframe)
    cleaned_dataframe = strip_text_columns(cleaned_dataframe)
    cleaned_dataframe = convert_numeric_columns(cleaned_dataframe)
    cleaned_dataframe = convert_date_columns(cleaned_dataframe)

    return cleaned_dataframe.reset_index(drop=True)
