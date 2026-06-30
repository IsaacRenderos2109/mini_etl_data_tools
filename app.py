"""Dashboard Streamlit para el mini sistema ETL."""

from datetime import datetime

import pandas as pd
import streamlit as st

from config import ENV_PATH, env_file_exists, get_missing_mysql_credentials
from extractor import load_file_object
from file_comparator import (
    compare_dataframes,
    comparison_to_excel_bytes,
    suggest_key_columns,
)
from loader import cargar_a_mysql, dataframe_to_excel_bytes
from process_logger import (
    dataframe_to_csv_bytes,
    read_process_history,
    register_process_log,
)
from report_generator import generate_excel_report_bytes, generate_pdf_report_bytes
from transformer import clean_dataframe
from validator import (
    generate_data_summary,
    split_valid_error_data,
    validate_custom_rules,
)
from visual_analyzer import (
    build_categorical_chart,
    build_date_chart,
    build_numeric_chart,
    get_categorical_columns,
    get_date_columns,
    get_numeric_columns,
)


TEMPLATES = ["General", "Ventas", "Estudiantes", "Inventario", "Clientes"]


def render_page_header() -> None:
    """Muestra encabezado principal del dashboard."""
    st.title("Mini ETL Data Tools")
    st.caption(
        "Dashboard para cargar, validar, limpiar, analizar y documentar datos "
        "desde archivos CSV o Excel."
    )


def show_section_intro(title: str, description: str) -> None:
    """Muestra titulo y descripcion breve para cada seccion."""
    st.subheader(title)
    st.caption(description)


def build_empty_values_dataframe(summary: dict) -> pd.DataFrame:
    """Convierte los valores vacios del resumen en una tabla visual."""
    return pd.DataFrame(
        {
            "columna": summary["columns"],
            "cantidad_vacios": [
                summary["empty_values"][column] for column in summary["columns"]
            ],
            "porcentaje_vacios": [
                summary["empty_percentages"][column] for column in summary["columns"]
            ],
        }
    )


def build_data_types_dataframe(summary: dict) -> pd.DataFrame:
    """Convierte los tipos de datos del resumen en una tabla visual."""
    return pd.DataFrame(
        {
            "columna": summary["columns"],
            "tipo_dato": [
                summary["data_types"][column] for column in summary["columns"]
            ],
        }
    )


def show_quality_summary(summary: dict) -> None:
    """Muestra metricas generales, vacios y tipos de datos."""
    metric_columns = st.columns(4)
    metric_columns[0].metric("Total de filas", summary["row_count"])
    metric_columns[1].metric("Total de columnas", summary["column_count"])
    metric_columns[2].metric("Valores vacios", sum(summary["empty_values"].values()))
    metric_columns[3].metric("Filas duplicadas", summary["duplicate_rows"])

    with st.expander("Valores vacios por columna", expanded=True):
        st.dataframe(build_empty_values_dataframe(summary), use_container_width=True)

    with st.expander("Tipos de datos", expanded=False):
        st.dataframe(build_data_types_dataframe(summary), use_container_width=True)


def reset_state_for_new_file(uploaded_filename: str) -> None:
    """Limpia resultados anteriores al subir otro archivo."""
    if st.session_state.get("source_filename") == uploaded_filename:
        return

    for key in [
        "original_dataframe",
        "original_summary",
        "clean_data",
        "final_summary",
        "validation_errors",
        "valid_data",
        "data_with_errors",
        "clean_excel",
        "report_excel",
        "report_pdf",
        "process_logged",
    ]:
        st.session_state.pop(key, None)

    st.session_state["source_filename"] = uploaded_filename


def load_uploaded_file(uploaded_file) -> None:
    """Carga y resume el archivo subido."""
    reset_state_for_new_file(uploaded_file.name)
    original_dataframe = load_file_object(uploaded_file, uploaded_file.name)
    original_summary = generate_data_summary(original_dataframe)
    st.session_state["original_dataframe"] = original_dataframe
    st.session_state["original_summary"] = original_summary


def process_cleaning(template: str) -> None:
    """Limpia, valida y prepara descargas del archivo cargado."""
    original_dataframe = st.session_state["original_dataframe"]
    clean_data = clean_dataframe(original_dataframe)
    final_summary = generate_data_summary(clean_data)
    validation_errors = validate_custom_rules(clean_data, template=template)
    valid_data, data_with_errors = split_valid_error_data(clean_data, validation_errors)

    st.session_state["clean_data"] = clean_data
    st.session_state["final_summary"] = final_summary
    st.session_state["validation_errors"] = validation_errors
    st.session_state["valid_data"] = valid_data
    st.session_state["data_with_errors"] = data_with_errors
    st.session_state["clean_excel"] = dataframe_to_excel_bytes(clean_data)
    st.session_state["report_excel"] = generate_excel_report_bytes(
        original_dataframe=original_dataframe,
        clean_dataframe=clean_data,
        source_filename=st.session_state["source_filename"],
        original_summary=st.session_state["original_summary"],
        final_summary=final_summary,
    )
    st.session_state["report_pdf"] = generate_pdf_report_bytes(
        source_filename=st.session_state["source_filename"],
        original_summary=st.session_state["original_summary"],
        final_summary=final_summary,
        validation_errors=validation_errors,
    )
    st.session_state["process_logged"] = False


def ensure_processed_data() -> bool:
    """Valida que existan datos procesados antes de usar pestanas avanzadas."""
    if "clean_data" not in st.session_state:
        st.info(
            "Primero carga un archivo y ejecuta la limpieza en las primeras pestanas."
        )
        return False

    return True


def log_current_process(mysql_status: str = "no ejecutada", mysql_table: str = "") -> None:
    """Registra el proceso actual en logs e historial."""
    if "clean_data" not in st.session_state:
        return

    original_summary = st.session_state["original_summary"]
    final_summary = st.session_state["final_summary"]
    errors_count = len(st.session_state.get("validation_errors", pd.DataFrame()))
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")

    process_info = {
        "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "nombre_archivo": st.session_state["source_filename"],
        "filas_originales": original_summary["row_count"],
        "columnas_originales": original_summary["column_count"],
        "filas_limpias": final_summary["row_count"],
        "duplicados_detectados": original_summary["duplicate_rows"],
        "errores_detectados": errors_count,
        "archivo_limpio_generado": f"archivo_limpio_{timestamp}.xlsx",
        "reporte_generado": f"reporte_etl_{timestamp}.xlsx",
        "carga_mysql": mysql_status,
        "nombre_tabla_mysql": mysql_table,
        "valores_vacios_encontrados": sum(original_summary["empty_values"].values()),
    }
    register_process_log(process_info)
    st.session_state["process_logged"] = True


def render_upload_tab() -> None:
    """Pestana para cargar y analizar archivo."""
    show_section_intro(
        "Cargar y analizar archivo",
        "Sube un archivo CSV o Excel para revisar su estructura y calidad inicial.",
    )
    uploaded_file = st.file_uploader(
        "Archivo de entrada",
        type=["csv", "xlsx"],
        help="Formatos soportados: .csv y .xlsx",
    )

    if uploaded_file is None:
        st.info("Carga un archivo para habilitar el flujo ETL.")
        return

    try:
        load_uploaded_file(uploaded_file)
    except (TypeError, ValueError) as error:
        st.error(f"No se pudo leer o validar el archivo: {error}")
        return

    st.success(f"Archivo cargado correctamente: {uploaded_file.name}")
    with st.expander("Vista previa de datos originales", expanded=True):
        st.dataframe(
            st.session_state["original_dataframe"].head(20),
            use_container_width=True,
        )

    st.subheader("Resumen de calidad original")
    show_quality_summary(st.session_state["original_summary"])


def render_cleaning_tab() -> None:
    """Pestana de limpieza y validaciones."""
    show_section_intro(
        "Limpieza y validacion",
        "Aplica limpieza basica y reglas inteligentes segun el tipo de datos.",
    )
    if "original_dataframe" not in st.session_state:
        st.info("Primero sube un archivo en la pestana Cargar y analizar archivo.")
        return

    template = st.selectbox(
        "Plantilla de validacion",
        TEMPLATES,
        help="Las reglas se aplican solo si existen columnas compatibles.",
    )

    if st.button("Limpiar y validar datos", type="primary", use_container_width=True):
        try:
            process_cleaning(template)
            log_current_process()
            st.success("Proceso completado: datos limpiados, validados y listos para descarga.")
        except (TypeError, ValueError) as error:
            st.error(f"No se pudieron limpiar o validar los datos: {error}")
            return

    if not ensure_processed_data():
        return

    clean_data = st.session_state["clean_data"]
    validation_errors = st.session_state["validation_errors"]
    valid_data = st.session_state["valid_data"]
    data_with_errors = st.session_state["data_with_errors"]

    metric_columns = st.columns(3)
    metric_columns[0].metric("Registros validos", len(valid_data))
    metric_columns[1].metric("Registros con errores", len(data_with_errors))
    metric_columns[2].metric("Errores detectados", len(validation_errors))

    with st.expander("Vista previa de datos limpios", expanded=True):
        st.dataframe(clean_data.head(20), use_container_width=True)

    st.subheader("Resumen de calidad final")
    show_quality_summary(st.session_state["final_summary"])

    with st.expander("Errores encontrados", expanded=not validation_errors.empty):
        if validation_errors.empty:
            st.success("No se detectaron errores con las reglas actuales.")
        else:
            st.dataframe(validation_errors, use_container_width=True)


def render_downloads_tab() -> None:
    """Pestana de descargas."""
    show_section_intro(
        "Descargas",
        "Exporta los resultados del proceso ETL en formatos listos para revisar o compartir.",
    )
    if not ensure_processed_data():
        return

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    validation_errors = st.session_state["validation_errors"]
    valid_data = st.session_state["valid_data"]
    data_with_errors = st.session_state["data_with_errors"]

    col1, col2 = st.columns(2)
    col1.download_button(
        "Descargar datos limpios",
        data=st.session_state["clean_excel"],
        file_name=f"datos_limpios_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    col2.download_button(
        "Descargar reporte Excel",
        data=st.session_state["report_excel"],
        file_name=f"reporte_etl_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    col3, col4 = st.columns(2)
    col3.download_button(
        "Descargar datos validos",
        data=dataframe_to_excel_bytes(valid_data),
        file_name=f"datos_validos_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    col4.download_button(
        "Descargar datos con errores",
        data=dataframe_to_excel_bytes(data_with_errors),
        file_name=f"datos_con_errores_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    col5, col6 = st.columns(2)
    col5.download_button(
        "Descargar errores de validacion",
        data=dataframe_to_excel_bytes(validation_errors),
        file_name=f"errores_validacion_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        disabled=validation_errors.empty,
        use_container_width=True,
    )
    col6.download_button(
        "Descargar reporte PDF",
        data=st.session_state["report_pdf"],
        file_name=f"reporte_etl_{timestamp}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )


def render_mysql_tab() -> None:
    """Pestana de carga a MySQL."""
    show_section_intro(
        "Carga a MySQL",
        "Inserta los datos limpios en una tabla MySQL usando las credenciales del archivo .env.",
    )
    if not ensure_processed_data():
        return

    st.warning("Verifica tus credenciales antes de ejecutar la carga.")

    if not env_file_exists():
        st.error(f"No existe el archivo .env esperado en: {ENV_PATH}")

    missing_credentials = get_missing_mysql_credentials()
    if missing_credentials:
        st.error("Faltan credenciales: " + ", ".join(missing_credentials))

    table_name = st.text_input(
        "Nombre de la tabla",
        value="datos_limpios",
        help="Se limpiaran caracteres invalidos automaticamente.",
    )

    if st.button("Cargar datos limpios a MySQL", type="primary", use_container_width=True):
        try:
            inserted_records = cargar_a_mysql(st.session_state["clean_data"], table_name)
            log_current_process(mysql_status="exitosa", mysql_table=table_name)
        except (ConnectionError, RuntimeError, TypeError, ValueError) as error:
            log_current_process(mysql_status=f"fallida: {error}", mysql_table=table_name)
            st.error(f"No se pudieron cargar los datos a MySQL: {error}")
            return

        st.success(f"Carga completada correctamente. Registros insertados: {inserted_records}")


def render_visual_tab() -> None:
    """Pestana de analisis visual automatico."""
    show_section_intro(
        "Analisis visual automatico",
        "Explora columnas categoricas, numericas y de fecha detectadas en los datos limpios.",
    )
    if not ensure_processed_data():
        return

    dataframe = st.session_state["clean_data"]
    categorical_columns = get_categorical_columns(dataframe)
    numeric_columns = get_numeric_columns(dataframe)
    date_columns = get_date_columns(dataframe)

    st.subheader("Columnas categoricas")
    if categorical_columns:
        selected_category = st.selectbox("Columna categorica", categorical_columns)
        st.plotly_chart(build_categorical_chart(dataframe, selected_category), use_container_width=True)
    else:
        st.info("No se detectaron columnas categoricas adecuadas.")

    st.subheader("Columnas numericas")
    if numeric_columns:
        selected_numeric = st.selectbox("Columna numerica", numeric_columns)
        st.dataframe(dataframe[selected_numeric].describe().to_frame("valor"), use_container_width=True)
        st.plotly_chart(build_numeric_chart(dataframe, selected_numeric), use_container_width=True)
    else:
        st.info("No se detectaron columnas numericas.")

    st.subheader("Columnas de fecha")
    if date_columns:
        selected_date = st.selectbox("Columna de fecha", date_columns)
        date_chart = build_date_chart(dataframe, selected_date)
        if date_chart is None:
            st.info("No hay fechas validas suficientes para graficar.")
        else:
            st.plotly_chart(date_chart, use_container_width=True)
    else:
        st.info("No se detectaron columnas de fecha.")


def render_comparator_tab() -> None:
    """Pestana para comparar dos archivos."""
    show_section_intro(
        "Comparador de archivos",
        "Compara dos versiones de un archivo para detectar cambios en columnas y registros.",
    )
    col_previous, col_new = st.columns(2)
    previous_file = col_previous.file_uploader(
        "Archivo anterior",
        type=["csv", "xlsx"],
        key="previous_file",
    )
    new_file = col_new.file_uploader(
        "Archivo nuevo",
        type=["csv", "xlsx"],
        key="new_file",
    )

    if previous_file is None or new_file is None:
        st.info("Sube dos archivos para comparar.")
        return

    try:
        previous_dataframe = load_file_object(previous_file, previous_file.name)
        new_dataframe = load_file_object(new_file, new_file.name)
    except (TypeError, ValueError) as error:
        st.error(f"No se pudieron leer los archivos: {error}")
        return

    key_options = ["Sin columna clave"] + suggest_key_columns(previous_dataframe, new_dataframe)
    selected_key = st.selectbox("Columna clave para comparar registros", key_options)
    key_column = None if selected_key == "Sin columna clave" else selected_key
    comparison = compare_dataframes(previous_dataframe, new_dataframe, key_column)

    st.subheader("Resumen de diferencias")
    st.dataframe(comparison["summary"], use_container_width=True)

    with st.expander("Columnas agregadas"):
        st.dataframe(comparison["added_columns"], use_container_width=True)
    with st.expander("Columnas eliminadas"):
        st.dataframe(comparison["removed_columns"], use_container_width=True)
    with st.expander("Registros nuevos"):
        st.dataframe(comparison["new_records"], use_container_width=True)
    with st.expander("Registros eliminados"):
        st.dataframe(comparison["removed_records"], use_container_width=True)
    with st.expander("Registros modificados"):
        st.dataframe(comparison["modified_records"], use_container_width=True)

    st.download_button(
        "Descargar comparacion en Excel",
        data=comparison_to_excel_bytes(comparison),
        file_name=f"comparacion_archivos_{datetime.now():%Y-%m-%d_%H%M}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )


def render_history_tab() -> None:
    """Pestana de historial de procesos."""
    show_section_intro(
        "Historial de procesos",
        "Consulta los procesos ETL registrados y descarga el historial general.",
    )
    history = read_process_history()

    if history.empty:
        st.info("Todavia no hay historial de procesos.")
        return

    st.dataframe(history, use_container_width=True)
    st.download_button(
        "Descargar historial",
        data=dataframe_to_csv_bytes(history),
        file_name="historial_procesos.csv",
        mime="text/csv",
        use_container_width=True,
    )


def render_help_tab() -> None:
    """Pestana de ayuda."""
    show_section_intro(
        "Ayuda e instrucciones",
        "Guia rapida para usar el sistema ETL sin perder el hilo.",
    )
    st.markdown(
        """
        ### Flujo recomendado
        1. Sube un archivo CSV o Excel.
        2. Revisa la vista previa y resumen de calidad.
        3. Elige una plantilla y ejecuta la limpieza.
        4. Descarga datos limpios, datos validos, errores y reportes.
        5. Configura `.env` si deseas cargar los datos limpios a MySQL.

        ### Plantillas disponibles
        - **General:** reglas basicas.
        - **Ventas:** fechas, montos, cantidades y cliente.
        - **Estudiantes:** nombre, grado, nota, correo y edad.
        - **Inventario:** producto, stock/cantidad y precio/costo.
        - **Clientes:** nombre, correo, telefono y documento/id.
        """
    )


def main() -> None:
    """Ejecuta la interfaz visual principal."""
    st.set_page_config(page_title="Mini Sistema ETL", layout="wide")
    render_page_header()

    tabs = st.tabs(
        [
            "Cargar y analizar archivo",
            "Limpieza y validacion",
            "Descargas",
            "Carga a MySQL",
            "Analisis visual",
            "Comparador de archivos",
            "Historial de procesos",
            "Ayuda",
        ]
    )

    with tabs[0]:
        render_upload_tab()
    with tabs[1]:
        render_cleaning_tab()
    with tabs[2]:
        render_downloads_tab()
    with tabs[3]:
        render_mysql_tab()
    with tabs[4]:
        render_visual_tab()
    with tabs[5]:
        render_comparator_tab()
    with tabs[6]:
        render_history_tab()
    with tabs[7]:
        render_help_tab()


if __name__ == "__main__":
    main()
