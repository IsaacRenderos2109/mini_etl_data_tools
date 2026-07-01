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
- Descarga de archivos Excel y reporte PDF.
- Analisis visual automatico con Plotly.
- Comparador de archivos.
- Carga opcional a MySQL usando variables de entorno.
- Logs e historial de procesos.

## Archivos BAT principales

El proyecto solo necesita estos BAT:

```text
instalar_dependencias.bat
abrir_dashboard.bat
```

No existe un BAT separado de diagnostico. Todo el diagnostico de instalacion esta integrado en `instalar_dependencias.bat`.

## Instalacion en una computadora nueva

Ejecuta primero:

```bat
instalar_dependencias.bat
```

El instalador inteligente:

- Verifica que estes en la carpeta correcta.
- Verifica `app.py`, `requirements.txt` y `.env.example`.
- Crea carpetas necesarias si faltan: `data`, `data/entrada`, `data/salida` y `logs`.
- Verifica conexion a internet.
- Busca Python con `python`, `py` y `py -3`.
- Requiere Python 3.10 o superior.
- Si no encuentra Python, intenta instalar Python 3.12 con `winget`.
- Si `winget` no existe, intenta descargar el instalador oficial desde python.org con PowerShell.
- Verifica `pip` y usa `ensurepip` si hace falta.
- Crea o reutiliza `venv`.
- Actualiza `pip`, `setuptools` y `wheel`.
- Instala `requirements.txt`.
- Reintenta instalacion de dependencias si falla una vez.
- Verifica librerias principales.
- Verifica que Streamlit funcione.
- Crea `.env` desde `.env.example` si no existe.
- Advierte que MySQL es opcional para usar el dashboard.
- Guarda un log en `logs/instalacion_YYYY-MM-DD_HH-MM-SS.log`.

Si algo falla, el instalador muestra el motivo, una posible causa, una solucion sugerida y no cierra la ventana automaticamente.

## Abrir el dashboard

Despues de instalar dependencias, ejecuta:

```bat
abrir_dashboard.bat
```

Este archivo:

- Entra automaticamente a la carpeta del proyecto.
- Verifica que exista `venv`.
- Activa `venv`.
- Verifica que Streamlit y dependencias principales esten instaladas.
- Ejecuta:

```bash
python -m streamlit run app.py
```

Si falta `venv`, muestra: `Ejecuta primero instalar_dependencias.bat`.

Si falta Streamlit o alguna dependencia principal, muestra que debes ejecutar `instalar_dependencias.bat`.

## Uso manual

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
streamlit run app.py
```

La version de consola tambien esta disponible:

```bash
python main.py
```

## Configuracion de MySQL

MySQL es opcional para usar el dashboard. Solo es necesario si quieres cargar datos limpios a una base de datos.

El repositorio incluye `.env.example`. Copialo como `.env`:

```bat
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

## Seguridad

`.gitignore` excluye:

```text
.env
venv/
temp_installers/
__pycache__/
*.pyc
logs/*
data/entrada/*
data/salida/*
```

Los archivos `.gitkeep` permiten conservar carpetas vacias necesarias en GitHub.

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
- Destaca validaciones automaticas por nombre de columna y plantillas por dominio.
- Explica que los datos con errores no se eliminan: se separan para revision.
- Menciona logs e historial como buenas practicas de trazabilidad.
- Aclara que MySQL usa `.env` para evitar credenciales en el codigo.
