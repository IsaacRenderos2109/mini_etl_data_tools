"""Punto de entrada del proyecto mini_etl_data_tools."""

from pathlib import Path

from config import INPUT_DIR
from extractor import load_file
from loader import cargar_a_mysql, save_to_csv, save_to_excel
from report_generator import generate_excel_report
from transformer import clean_dataframe
from validator import generate_data_summary


SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}


def get_available_files() -> list[Path]:
    """Obtiene los archivos CSV y Excel disponibles en data/entrada."""
    return sorted(
        file_path
        for file_path in INPUT_DIR.iterdir()
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def show_menu() -> None:
    """Muestra el menu principal del sistema."""
    print("\n====================================")
    print("      MINI SISTEMA ETL")
    print("====================================")
    print("1. Procesar archivo CSV o Excel")
    print("2. Ver archivos disponibles en data/entrada")
    print("3. Salir")


def show_available_files(input_files: list[Path]) -> None:
    """Muestra los archivos disponibles de forma numerada."""
    if not input_files:
        print(f"\nNo hay archivos CSV o Excel disponibles en: {INPUT_DIR}")
        return

    print("\nArchivos disponibles:")
    for index, file_path in enumerate(input_files, start=1):
        print(f"{index}. {file_path.name}")


def choose_file(input_files: list[Path]) -> Path | None:
    """Permite al usuario elegir un archivo de la lista."""
    show_available_files(input_files)

    if not input_files:
        return None

    selected_option = input("\nElige el numero del archivo a procesar: ").strip()

    if not selected_option.isdigit():
        print("Opcion no valida. Debes ingresar un numero.")
        return None

    selected_index = int(selected_option)

    if selected_index < 1 or selected_index > len(input_files):
        print("Opcion no valida. El numero elegido no existe en la lista.")
        return None

    return input_files[selected_index - 1]


def print_data_summary(summary: dict) -> None:
    """Muestra en consola el resumen del DataFrame de forma ordenada."""
    print("\nResumen del archivo")
    print("=" * 50)
    print(f"Filas: {summary['row_count']}")
    print(f"Columnas: {summary['column_count']}")
    print(f"Filas duplicadas: {summary['duplicate_rows']}")

    print("\nColumnas:")
    for column in summary["columns"]:
        print(f"- {column}")

    print("\nDetalle por columna:")
    for column in summary["columns"]:
        data_type = summary["data_types"][column]
        empty_count = summary["empty_values"][column]
        empty_percentage = summary["empty_percentages"][column]
        unique_count = summary["unique_values"][column]

        print(f"- {column}")
        print(f"  Tipo de dato: {data_type}")
        print(f"  Valores vacios: {empty_count} ({empty_percentage}%)")
        print(f"  Valores unicos: {unique_count}")


def process_file(file_to_load: Path) -> None:
    """Ejecuta el flujo ETL completo para un archivo seleccionado."""
    try:
        print(f"\nLeyendo archivo: {file_to_load.name}")
        dataframe = load_file(file_to_load)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error al cargar el archivo: {error}")
        return

    print(f"Archivo cargado correctamente: {file_to_load.name}")

    try:
        print("Validando datos originales...")
        original_dataframe = dataframe.copy()
        original_summary = generate_data_summary(original_dataframe)

        print("Limpiando datos...")
        clean_data = clean_dataframe(dataframe)

        print("Validando datos limpios...")
        final_summary = generate_data_summary(clean_data)
    except (TypeError, ValueError) as error:
        print(f"Error durante la validacion o limpieza: {error}")
        return

    print_data_summary(final_summary)

    print("\nVista previa:")
    print(clean_data.head())

    try:
        print("\nGuardando archivo limpio...")
        csv_output_path = save_to_csv(clean_data)
        excel_output_path = save_to_excel(clean_data)
    except (OSError, TypeError, ValueError) as error:
        print(f"Error al guardar el archivo limpio: {error}")
        return

    print("\nArchivos limpios guardados:")
    print(f"- CSV: {csv_output_path}")
    print(f"- Excel: {excel_output_path}")

    try:
        print("\nGenerando reporte Excel...")
        report_output_path = generate_excel_report(
            original_dataframe=original_dataframe,
            clean_dataframe=clean_data,
            source_filename=file_to_load.name,
            original_summary=original_summary,
            final_summary=final_summary,
        )
    except (OSError, TypeError, ValueError) as error:
        print(f"Error al generar el reporte Excel: {error}")
        return

    print("\nReporte generado:")
    print(f"- Excel: {report_output_path}")

    print("\nResumen final del proceso")
    print("=" * 50)
    print(f"Archivo procesado: {file_to_load.name}")
    print(f"Filas originales: {original_summary['row_count']}")
    print(f"Columnas originales: {original_summary['column_count']}")
    print(f"Filas finales: {final_summary['row_count']}")
    print(f"Columnas finales: {final_summary['column_count']}")
    print(f"Duplicados encontrados: {original_summary['duplicate_rows']}")
    print(
        "Duplicados eliminados: "
        f"{max(original_summary['duplicate_rows'] - final_summary['duplicate_rows'], 0)}"
    )

    mysql_option = input("\nDeseas cargar los datos limpios a MySQL? (s/n): ").strip().lower()

    if mysql_option != "s":
        print("Carga a MySQL omitida.")
        return

    table_name = input("Nombre de la tabla MySQL: ").strip()

    try:
        inserted_records = cargar_a_mysql(clean_data, table_name)
    except (ConnectionError, RuntimeError, TypeError, ValueError) as error:
        print(f"Error al cargar datos a MySQL: {error}")
        return

    print(f"Carga a MySQL completada. Registros insertados: {inserted_records}")


def main() -> None:
    """Ejecuta el menu principal del mini sistema ETL."""
    while True:
        show_menu()
        option = input("\nSelecciona una opcion: ").strip()

        if option == "1":
            selected_file = choose_file(get_available_files())

            if selected_file is not None:
                process_file(selected_file)

        elif option == "2":
            show_available_files(get_available_files())

        elif option == "3":
            print("\nSaliendo del sistema ETL.")
            break

        else:
            print("\nOpcion no valida. Elige 1, 2 o 3.")


if __name__ == "__main__":
    main()
