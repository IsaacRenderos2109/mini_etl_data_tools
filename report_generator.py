"""Funciones para generar reportes Excel del proceso ETL."""

from datetime import datetime
from io import BytesIO
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import OUTPUT_DIR


def _validate_dataframe(dataframe: pd.DataFrame, dataframe_name: str) -> None:
    """Valida que el objeto recibido sea un DataFrame de pandas."""
    if dataframe is None:
        raise ValueError(f"No se recibio el DataFrame {dataframe_name}.")

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError(f"{dataframe_name} debe ser un DataFrame de pandas.")


def generate_report_filename(prefix: str = "reporte_etl") -> str:
    """Genera un nombre automatico para el reporte Excel."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    return f"{prefix}_{timestamp}.xlsx"


def _build_summary_sheet(
    source_filename: str,
    process_datetime: datetime,
    original_summary: dict,
    final_summary: dict,
) -> pd.DataFrame:
    """Construye los datos de la hoja Resumen."""
    duplicates_removed = (
        original_summary["duplicate_rows"] - final_summary["duplicate_rows"]
    )

    return pd.DataFrame(
        {
            "metrica": [
                "nombre_archivo_procesado",
                "fecha_hora_proceso",
                "filas_originales",
                "columnas_originales",
                "filas_finales",
                "duplicados_encontrados",
                "duplicados_eliminados",
            ],
            "valor": [
                source_filename,
                process_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                original_summary["row_count"],
                original_summary["column_count"],
                final_summary["row_count"],
                original_summary["duplicate_rows"],
                max(duplicates_removed, 0),
            ],
        }
    )


def _build_empty_values_sheet(final_summary: dict) -> pd.DataFrame:
    """Construye los datos de la hoja Valores vacios."""
    return pd.DataFrame(
        {
            "columna": final_summary["columns"],
            "cantidad_vacios": [
                final_summary["empty_values"][column]
                for column in final_summary["columns"]
            ],
            "porcentaje_vacios": [
                final_summary["empty_percentages"][column]
                for column in final_summary["columns"]
            ],
        }
    )


def _build_data_types_sheet(
    original_dataframe: pd.DataFrame,
    clean_dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Construye los datos de la hoja Tipos de datos."""
    rows = []
    max_columns = max(len(original_dataframe.columns), len(clean_dataframe.columns))

    for index in range(max_columns):
        original_column = (
            original_dataframe.columns[index]
            if index < len(original_dataframe.columns)
            else ""
        )
        final_column = (
            clean_dataframe.columns[index]
            if index < len(clean_dataframe.columns)
            else original_column
        )
        original_type = (
            str(original_dataframe.dtypes.iloc[index])
            if index < len(original_dataframe.columns)
            else ""
        )
        final_type = (
            str(clean_dataframe.dtypes.iloc[index])
            if index < len(clean_dataframe.columns)
            else ""
        )

        rows.append(
            {
                "columna": final_column,
                "columna_original": original_column,
                "tipo_dato_original": original_type,
                "tipo_dato_final": final_type,
            }
        )

    return pd.DataFrame(rows)


def generate_excel_report(
    original_dataframe: pd.DataFrame,
    clean_dataframe: pd.DataFrame,
    source_filename: str,
    original_summary: dict,
    final_summary: dict,
    output_dir: str | Path = OUTPUT_DIR,
    filename: str | None = None,
) -> Path:
    """Genera un reporte Excel con resumen, vacios, tipos y muestra limpia."""
    _validate_dataframe(original_dataframe, "original_dataframe")
    _validate_dataframe(clean_dataframe, "clean_dataframe")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        filename = generate_report_filename()

    report_path = output_path / filename
    process_datetime = datetime.now()

    summary_sheet = _build_summary_sheet(
        source_filename=source_filename,
        process_datetime=process_datetime,
        original_summary=original_summary,
        final_summary=final_summary,
    )
    empty_values_sheet = _build_empty_values_sheet(final_summary)
    data_types_sheet = _build_data_types_sheet(original_dataframe, clean_dataframe)
    clean_sample_sheet = clean_dataframe.head(20)

    # Cada DataFrame se escribe en una hoja independiente del reporte.
    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        summary_sheet.to_excel(writer, sheet_name="Resumen", index=False)
        empty_values_sheet.to_excel(writer, sheet_name="Valores vacios", index=False)
        data_types_sheet.to_excel(writer, sheet_name="Tipos de datos", index=False)
        clean_sample_sheet.to_excel(
            writer,
            sheet_name="Muestra datos limpios",
            index=False,
        )

    return report_path


def generate_excel_report_bytes(
    original_dataframe: pd.DataFrame,
    clean_dataframe: pd.DataFrame,
    source_filename: str,
    original_summary: dict,
    final_summary: dict,
) -> bytes:
    """Genera un reporte Excel en memoria para descargar desde Streamlit."""
    _validate_dataframe(original_dataframe, "original_dataframe")
    _validate_dataframe(clean_dataframe, "clean_dataframe")

    output = BytesIO()
    process_datetime = datetime.now()
    summary_sheet = _build_summary_sheet(
        source_filename=source_filename,
        process_datetime=process_datetime,
        original_summary=original_summary,
        final_summary=final_summary,
    )
    empty_values_sheet = _build_empty_values_sheet(final_summary)
    data_types_sheet = _build_data_types_sheet(original_dataframe, clean_dataframe)
    clean_sample_sheet = clean_dataframe.head(20)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_sheet.to_excel(writer, sheet_name="Resumen", index=False)
        empty_values_sheet.to_excel(writer, sheet_name="Valores vacios", index=False)
        data_types_sheet.to_excel(writer, sheet_name="Tipos de datos", index=False)
        clean_sample_sheet.to_excel(
            writer,
            sheet_name="Muestra datos limpios",
            index=False,
        )

    return output.getvalue()


def generate_pdf_report_bytes(
    source_filename: str,
    original_summary: dict,
    final_summary: dict,
    validation_errors: pd.DataFrame | None = None,
) -> bytes:
    """Genera un reporte PDF ejecutivo del proceso ETL."""
    output = BytesIO()
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(output, pagesize=letter)
    elements = []
    errors_count = 0 if validation_errors is None else len(validation_errors)
    empty_values = final_summary.get("empty_values", {})
    top_empty_values = sorted(empty_values.items(), key=lambda item: item[1], reverse=True)[:10]

    elements.append(Paragraph("Reporte ETL", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Fecha y hora: {datetime.now():%Y-%m-%d %H:%M:%S}", styles["Normal"]))
    elements.append(Paragraph(f"Archivo procesado: {source_filename}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    summary_data = [
        ["Metrica", "Valor"],
        ["Filas originales", original_summary["row_count"]],
        ["Columnas originales", original_summary["column_count"]],
        ["Filas finales", final_summary["row_count"]],
        ["Columnas finales", final_summary["column_count"]],
        ["Duplicados encontrados", original_summary["duplicate_rows"]],
        ["Errores detectados", errors_count],
    ]
    summary_table = Table(summary_data, hAlign="LEFT")
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Valores vacios principales", styles["Heading2"]))
    if top_empty_values:
        empty_table = Table([["Columna", "Vacios"], *top_empty_values], hAlign="LEFT")
        empty_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
        elements.append(empty_table)
    else:
        elements.append(Paragraph("No se detectaron valores vacios.", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Columnas procesadas", styles["Heading2"]))
    elements.append(Paragraph(", ".join(map(str, final_summary["columns"])), styles["Normal"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Conclusiones automaticas", styles["Heading2"]))

    conclusions = []
    if final_summary["row_count"] < original_summary["row_count"]:
        conclusions.append("Se eliminaron filas durante la limpieza, principalmente duplicados o filas vacias.")
    if errors_count > 0:
        conclusions.append("Se detectaron registros que requieren revision antes de carga definitiva.")
    if not conclusions:
        conclusions.append("El archivo no presenta alertas criticas segun las reglas configuradas.")

    for conclusion in conclusions:
        elements.append(Paragraph(f"- {conclusion}", styles["Normal"]))

    document.build(elements)
    return output.getvalue()
