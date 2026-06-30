# mini_etl_data_tools

Mini sistema ETL en Python para portafolio de Ciencia de Datos. Permite cargar archivos CSV o Excel, analizar calidad de datos, limpiar registros, validar errores, generar reportes, comparar archivos, visualizar datos y cargar datos limpios a MySQL.

## Funciones principales

- Dashboard visual con Streamlit.
- Carga de archivos CSV y Excel.
- Vista previa de datos originales y limpios.
- Resumen de calidad con filas, columnas, duplicados, valores vacios, tipos de datos y valores unicos.
- Limpieza basica de columnas, duplicados, filas vacias, textos, fechas y numeros.
- Validaciones inteligentes segun nombres de columnas.
- Plantillas de validacion: General, Ventas, Estudiantes, Inventario y Clientes.
- Separacion de datos validos y datos con errores.
- Descarga de archivos Excel: datos limpios, datos validos, datos con errores y errores de validacion.
- Reporte ETL en Excel y PDF.
- Analisis visual automatico con Plotly.
- Comparador de archivos.
- Carga opcional a MySQL usando variables de entorno.
- Logs e historial de procesos.

## Estructura del proyecto

```text
mini_etl_data_tools/
|-- app.py
|-- main.py
|-- extractor.py
|-- transformer.py
|-- validator.py
|-- loader.py
|-- report_generator.py
|-- file_comparator.py
|-- visual_analyzer.py
|-- process_logger.py
|-- config.py
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- instalar_dependencias.bat
|-- abrir_dashboard.bat
|-- data/
|   |-- entrada/
|   |   `-- .gitkeep
|   `-- salida/
|       `-- .gitkeep
`-- logs/
    `-- .gitkeep
```

## Tecnologias usadas

- Python 3.10+
- pandas
- openpyxl
- Streamlit
- Plotly
- python-dotenv
- SQLAlchemy
- mysql-connector-python
- reportlab

## Instalacion en Windows

Ejecuta con doble clic:

```bat
instalar_dependencias.bat
```

El instalador:

1. Verifica `python --version`.
2. Verifica `py --version`.
3. Si Python no existe, intenta instalar Python 3.12 con winget:

```bat
winget install -e --id Python.Python.3.12
```

4. Crea el entorno virtual `venv`.
5. Activa `venv`.
6. Actualiza `pip`.
7. Instala `requirements.txt`.

Si `winget` no esta disponible, instala Python manualmente desde [python.org](https://www.python.org/) y marca la opcion **Add python.exe to PATH**.

## Abrir el dashboard

Despues de instalar dependencias, ejecuta con doble clic:

```bat
abrir_dashboard.bat
```

Tambien puedes abrirlo manualmente:

```bash
streamlit run app.py
```

## Uso general

1. Abre el dashboard.
2. Sube un archivo CSV o Excel.
3. Revisa la vista previa y el resumen de calidad.
4. Elige una plantilla de validacion.
5. Ejecuta la limpieza.
6. Descarga datos limpios, datos validos, datos con errores y reportes.
7. Opcionalmente carga los datos limpios a MySQL.

La version de consola se mantiene disponible:

```bash
python main.py
```

## Configuracion de MySQL

El repositorio incluye `.env.example`. Copialo como `.env`:

```bash
copy .env.example .env
```

Edita `.env` con tus propias credenciales:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=tu_password_aqui
MYSQL_DATABASE=etl_database
```

No subas `.env` a GitHub. El archivo esta protegido por `.gitignore`.

Puedes crear la base de datos manualmente:

```sql
CREATE DATABASE etl_database;
```

Si el usuario de MySQL tiene permisos, la aplicacion tambien intenta crear la base configurada.

## Reportes generados

- `datos_limpios.xlsx`
- `datos_validos.xlsx`
- `datos_con_errores.xlsx`
- `errores_validacion.xlsx`
- `reporte_etl.xlsx`
- `reporte_etl.pdf`
- `comparacion_archivos.xlsx`
- `logs/proceso_YYYY-MM-DD_HH-MM-SS.log`
- `logs/historial_procesos.csv`

## Plantillas de validacion

- **General:** limpieza y validacion general.
- **Ventas:** fechas, cliente, montos, precios, totales y cantidades.
- **Estudiantes:** nombre, grado, nota, correo y edad.
- **Inventario:** producto, stock/cantidad y precio/costo.
- **Clientes:** nombre, correo, telefono, documento o id.

Las reglas solo se aplican cuando existen columnas compatibles.

## Comparador de archivos

La seccion **Comparador de archivos** permite subir un archivo anterior y uno nuevo. Puede comparar filas, columnas agregadas, columnas eliminadas, registros nuevos, registros eliminados y registros modificados si seleccionas una columna clave como `id`, `codigo`, `correo` o `nombre`.

## Capturas pendientes

Para publicar el proyecto en GitHub o portafolio se recomienda agregar capturas de:

- Pantalla principal del dashboard.
- Resumen de calidad.
- Tabla de errores de validacion.
- Analisis visual.
- Reporte PDF generado.
- Comparador de archivos.

## Recomendaciones para entrevista

- Explica la arquitectura modular: extraccion, transformacion, validacion, carga y reportes.
- Menciona que el dashboard reutiliza los mismos modulos que la version de consola.
- Destaca las validaciones automaticas por nombre de columna y plantillas por dominio.
- Explica que los datos con errores no se eliminan: se separan para revision.
- Menciona logs e historial como buenas practicas de trazabilidad.
- Aclara que MySQL usa `.env` para evitar credenciales en el codigo.

## Archivos ignorados por Git

```text
.env
venv/
__pycache__/
*.pyc
logs/*
!logs/.gitkeep
data/entrada/*
!data/entrada/.gitkeep
data/salida/*
!data/salida/.gitkeep
```
