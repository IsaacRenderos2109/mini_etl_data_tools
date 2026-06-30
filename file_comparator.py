"""Comparacion de archivos CSV o Excel para el dashboard."""

from io import BytesIO

import pandas as pd


def suggest_key_columns(first_dataframe: pd.DataFrame, second_dataframe: pd.DataFrame) -> list[str]:
    """Sugiere columnas clave comunes para comparar registros."""
    preferred_keywords = ["id", "codigo", "dui", "correo", "email", "nombre"]
    common_columns = [
        column for column in first_dataframe.columns if column in set(second_dataframe.columns)
    ]
    suggested = [
        column
        for column in common_columns
        if any(keyword in str(column).lower() for keyword in preferred_keywords)
    ]

    return suggested or common_columns


def compare_dataframes(
    previous_dataframe: pd.DataFrame,
    new_dataframe: pd.DataFrame,
    key_column: str | None = None,
) -> dict:
    """Compara dos DataFrames y retorna diferencias principales."""
    previous_columns = set(previous_dataframe.columns)
    new_columns = set(new_dataframe.columns)
    added_columns = sorted(new_columns - previous_columns)
    removed_columns = sorted(previous_columns - new_columns)

    result = {
        "summary": pd.DataFrame(
            [
                {"metrica": "filas_archivo_anterior", "valor": len(previous_dataframe)},
                {"metrica": "filas_archivo_nuevo", "valor": len(new_dataframe)},
                {"metrica": "columnas_agregadas", "valor": len(added_columns)},
                {"metrica": "columnas_eliminadas", "valor": len(removed_columns)},
            ]
        ),
        "added_columns": pd.DataFrame({"columna": added_columns}),
        "removed_columns": pd.DataFrame({"columna": removed_columns}),
        "new_records": pd.DataFrame(),
        "removed_records": pd.DataFrame(),
        "modified_records": pd.DataFrame(),
    }

    if not key_column or key_column not in previous_dataframe.columns or key_column not in new_dataframe.columns:
        return result

    previous_indexed = previous_dataframe.drop_duplicates(subset=[key_column]).set_index(key_column)
    new_indexed = new_dataframe.drop_duplicates(subset=[key_column]).set_index(key_column)
    previous_keys = set(previous_indexed.index)
    new_keys = set(new_indexed.index)
    common_keys = list(previous_keys & new_keys)
    common_columns = sorted((previous_columns & new_columns) - {key_column})

    result["new_records"] = new_indexed.loc[list(new_keys - previous_keys)].reset_index()
    result["removed_records"] = previous_indexed.loc[list(previous_keys - new_keys)].reset_index()

    modified_rows = []
    for key in common_keys:
        changes = {}
        for column in common_columns:
            old_value = previous_indexed.at[key, column]
            new_value = new_indexed.at[key, column]
            if pd.isna(old_value) and pd.isna(new_value):
                continue

            if str(old_value) != str(new_value):
                changes[f"{column}_anterior"] = old_value
                changes[f"{column}_nuevo"] = new_value

        if changes:
            changes[key_column] = key
            modified_rows.append(changes)

    result["modified_records"] = pd.DataFrame(modified_rows)
    result["summary"] = pd.concat(
        [
            result["summary"],
            pd.DataFrame(
                [
                    {"metrica": "registros_nuevos", "valor": len(result["new_records"])},
                    {"metrica": "registros_eliminados", "valor": len(result["removed_records"])},
                    {"metrica": "registros_modificados", "valor": len(result["modified_records"])},
                ]
            ),
        ],
        ignore_index=True,
    )

    return result


def comparison_to_excel_bytes(comparison: dict) -> bytes:
    """Convierte el resultado de comparacion a Excel en memoria."""
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        comparison["summary"].to_excel(writer, sheet_name="Resumen", index=False)
        comparison["added_columns"].to_excel(writer, sheet_name="Columnas agregadas", index=False)
        comparison["removed_columns"].to_excel(writer, sheet_name="Columnas eliminadas", index=False)
        comparison["new_records"].to_excel(writer, sheet_name="Registros nuevos", index=False)
        comparison["removed_records"].to_excel(writer, sheet_name="Registros eliminados", index=False)
        comparison["modified_records"].to_excel(writer, sheet_name="Registros modificados", index=False)

    return output.getvalue()
