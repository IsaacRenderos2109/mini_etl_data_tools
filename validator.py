"""Funciones para resumir y validar la calidad inicial de un DataFrame."""

import re
import unicodedata

import pandas as pd


def generate_data_summary(dataframe: pd.DataFrame) -> dict:
    """Genera un resumen basico de estructura y calidad del DataFrame."""
    if dataframe is None:
        raise ValueError("No se recibio un DataFrame para validar.")

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("El objeto recibido debe ser un DataFrame de pandas.")

    row_count = len(dataframe)
    empty_values = dataframe.isna().sum()

    # Se evita division entre cero cuando el DataFrame no tiene filas.
    if row_count == 0:
        empty_percentages = empty_values * 0
    else:
        empty_percentages = (empty_values / row_count) * 100

    return {
        "row_count": row_count,
        "column_count": len(dataframe.columns),
        "columns": list(dataframe.columns),
        "data_types": dataframe.dtypes.astype(str).to_dict(),
        "empty_values": empty_values.to_dict(),
        "empty_percentages": empty_percentages.round(2).to_dict(),
        "duplicate_rows": int(dataframe.duplicated().sum()),
        "unique_values": dataframe.nunique(dropna=True).to_dict(),
    }


def _normalize_text(value: object) -> str:
    """Normaliza texto para comparar nombres de columnas sin tildes."""
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(character for character in text if not unicodedata.combining(character))


def _column_matches(column_name: str, keywords: list[str]) -> bool:
    """Indica si una columna contiene alguna palabra clave."""
    normalized_column = _normalize_text(column_name)
    normalized_keywords = [_normalize_text(keyword) for keyword in keywords]
    return any(keyword in normalized_column for keyword in normalized_keywords)


def _is_empty(value: object) -> bool:
    """Detecta valores vacios comunes."""
    if pd.isna(value):
        return True

    return isinstance(value, str) and value.strip() == ""


def _to_number(value: object) -> float | None:
    """Convierte valores con simbolos comunes a numero."""
    if _is_empty(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    cleaned_value = re.sub(r"[$,\s]", "", str(value))

    try:
        return float(cleaned_value)
    except ValueError:
        return None


def _add_error(
    errors: list[dict],
    row_index: int,
    column_name: str,
    value: object,
    error_type: str,
    description: str,
) -> None:
    """Agrega un error de validacion con estructura uniforme."""
    errors.append(
        {
            "fila": row_index + 2,
            "columna": column_name,
            "valor_problematico": "" if pd.isna(value) else value,
            "tipo_error": error_type,
            "descripcion": description,
        }
    )


def validate_custom_rules(
    dataframe: pd.DataFrame,
    template: str = "General",
) -> pd.DataFrame:
    """Valida datos segun nombres de columnas y plantilla seleccionada."""
    if dataframe is None:
        raise ValueError("No se recibio un DataFrame para validar.")

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("El objeto recibido debe ser un DataFrame de pandas.")

    errors: list[dict] = []
    template_name = _normalize_text(template)
    required_keywords = ["nombre", "cliente", "estudiante", "id", "documento", "fecha", "correo"]

    if template_name == "ventas":
        required_keywords.extend(["cliente", "fecha"])
    elif template_name == "estudiantes":
        required_keywords.extend(["nombre", "grado", "nota"])
    elif template_name == "inventario":
        required_keywords.extend(["producto", "stock", "cantidad"])
    elif template_name == "clientes":
        required_keywords.extend(["nombre", "correo", "telefono", "documento", "id"])

    for column_name in dataframe.columns:
        series = dataframe[column_name]

        if _column_matches(column_name, required_keywords):
            for row_index, value in series.items():
                if _is_empty(value):
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "campo_obligatorio_vacio",
                        "Campo critico vacio.",
                    )

        if _column_matches(column_name, ["correo", "email", "mail"]):
            email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
            for row_index, value in series.dropna().items():
                value_text = str(value).strip()
                if value_text and not email_pattern.match(value_text):
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "correo_invalido",
                        "Correo sin formato valido.",
                    )

        if _column_matches(column_name, ["telefono", "celular", "phone"]):
            for row_index, value in series.dropna().items():
                digits = re.sub(r"\D", "", str(value))
                if digits and len(digits) < 7:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "telefono_invalido",
                        "Telefono con menos de 7 digitos.",
                    )

        if _column_matches(column_name, ["precio", "monto", "total", "costo", "valor"]):
            for row_index, value in series.items():
                if _is_empty(value):
                    continue

                numeric_value = _to_number(value)
                if numeric_value is None:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "numero_invalido",
                        "Monto o precio no numerico.",
                    )
                elif numeric_value < 0:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "numero_negativo",
                        "Monto o precio negativo.",
                    )

        if _column_matches(column_name, ["cantidad", "unidades", "stock"]):
            for row_index, value in series.items():
                if _is_empty(value):
                    continue

                numeric_value = _to_number(value)
                if numeric_value is None:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "cantidad_invalida",
                        "Cantidad no numerica.",
                    )
                elif numeric_value < 0:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "cantidad_negativa",
                        "Cantidad negativa.",
                    )

        if _column_matches(column_name, ["fecha"]):
            for row_index, value in series.items():
                if _is_empty(value):
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "fecha_vacia",
                        "Fecha vacia en columna de fecha.",
                    )
                    continue

                converted_date = pd.to_datetime(value, errors="coerce", dayfirst=True, format="mixed")
                if pd.isna(converted_date):
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "fecha_invalida",
                        "Fecha invalida o imposible.",
                    )

        if _column_matches(column_name, ["nota", "calificacion", "score", "puntaje"]):
            for row_index, value in series.items():
                if _is_empty(value):
                    continue

                numeric_value = _to_number(value)
                if numeric_value is None or numeric_value < 0 or numeric_value > 10:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "calificacion_invalida",
                        "Calificacion fuera del rango 0 a 10.",
                    )

        if _column_matches(column_name, ["edad"]):
            for row_index, value in series.items():
                if _is_empty(value):
                    continue

                numeric_value = _to_number(value)
                if numeric_value is None:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "edad_invalida",
                        "Edad no numerica.",
                    )
                elif numeric_value < 0:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "edad_negativa",
                        "Edad negativa.",
                    )
                elif numeric_value > 120:
                    _add_error(
                        errors,
                        row_index,
                        column_name,
                        value,
                        "edad_sospechosa",
                        "Edad mayor a 120.",
                    )

    return pd.DataFrame(
        errors,
        columns=["fila", "columna", "valor_problematico", "tipo_error", "descripcion"],
    )


def split_valid_error_data(
    dataframe: pd.DataFrame,
    validation_errors: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa filas validas y filas con errores criticos."""
    if validation_errors.empty:
        return dataframe.copy(), dataframe.iloc[0:0].copy()

    error_indexes = validation_errors["fila"].dropna().astype(int) - 2
    valid_error_indexes = sorted(
        index for index in set(error_indexes.tolist()) if 0 <= index < len(dataframe)
    )

    data_with_errors = dataframe.iloc[valid_error_indexes].copy()
    valid_data = dataframe.drop(dataframe.index[valid_error_indexes]).copy()

    return valid_data.reset_index(drop=True), data_with_errors.reset_index(drop=True)
