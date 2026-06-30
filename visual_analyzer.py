"""Analisis visual automatico para el dashboard Streamlit."""

import pandas as pd
import plotly.express as px


def get_categorical_columns(dataframe: pd.DataFrame) -> list[str]:
    """Detecta columnas categoricas utiles para graficos de barras."""
    return [
        column
        for column in dataframe.select_dtypes(include=["object", "string", "category"]).columns
        if dataframe[column].nunique(dropna=True) <= 50
    ]


def get_numeric_columns(dataframe: pd.DataFrame) -> list[str]:
    """Detecta columnas numericas."""
    return list(dataframe.select_dtypes(include=["number"]).columns)


def get_date_columns(dataframe: pd.DataFrame) -> list[str]:
    """Detecta columnas de fecha."""
    return list(dataframe.select_dtypes(include=["datetime", "datetimetz"]).columns)


def build_categorical_chart(dataframe: pd.DataFrame, column: str):
    """Crea grafico de barras con top 10 valores frecuentes."""
    counts = dataframe[column].value_counts(dropna=False).head(10).reset_index()
    counts.columns = [column, "conteo"]
    return px.bar(counts, x=column, y="conteo", title=f"Top 10 valores en {column}")


def build_numeric_chart(dataframe: pd.DataFrame, column: str):
    """Crea histograma para una columna numerica."""
    return px.histogram(dataframe, x=column, title=f"Distribucion de {column}")


def build_date_chart(dataframe: pd.DataFrame, column: str):
    """Crea grafico de linea con conteo temporal."""
    date_series = pd.to_datetime(dataframe[column], errors="coerce").dropna()

    if date_series.empty:
        return None

    grouped = date_series.dt.to_period("M").value_counts().sort_index()
    chart_data = grouped.reset_index()
    chart_data.columns = ["periodo", "conteo"]
    chart_data["periodo"] = chart_data["periodo"].astype(str)

    return px.line(chart_data, x="periodo", y="conteo", markers=True, title=f"Conteo por mes en {column}")
