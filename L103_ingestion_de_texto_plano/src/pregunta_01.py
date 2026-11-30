import re
from pathlib import Path

import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_FOLDER / "data" / "clusters_report.txt"

CLUSTER_PATTERN = re.compile(r"^\s*(\d+)\s+(\d+)\s+([\d,]+)\s*%\s*(.*)$")
COLUMNS = (
    "cluster",
    "cantidad_de_palabras_clave",
    "porcentaje_de_palabras_clave",
    "principales_palabras_clave",
)


def read_report_lines(input_file):
    """Read the report and return its lines without line breaks."""
    with Path(input_file).open("r", encoding="utf-8") as file:
        return [line.rstrip("\n") for line in file]


def group_cluster_records(lines):
    """Join each cluster row with its keyword continuation lines."""
    records = []

    for line in lines:
        match = CLUSTER_PATTERN.match(line)

        if match:
            cluster, quantity, percentage, keywords = match.groups()
            records.append([cluster, quantity, percentage, [keywords]])
        elif records and line.strip():
            records[-1][3].append(line.strip())

    return records


def clean_keywords(keyword_lines):
    """Return the keywords as a single text separated by ', '."""
    text = re.sub(r"\s+", " ", " ".join(keyword_lines)).strip().rstrip(".")
    keywords = [keyword.strip() for keyword in text.split(",") if keyword.strip()]
    return ", ".join(keywords)


def make_clean_records(records):
    """Convert each raw cluster record to its final data types."""
    return [
        (
            int(cluster),
            int(quantity),
            float(percentage.replace(",", ".")),
            clean_keywords(keyword_lines),
        )
        for cluster, quantity, percentage, keyword_lines in records
    ]


def pregunta_01():
    """
    El archivo `data/clusters_report.txt` es un reporte de clústeres de
    palabras clave pensado para ser leído por una persona, no por un programa:
    los encabezados ocupan varias líneas, las columnas están alineadas con
    espacios y la lista de palabras clave de un clúster continúa en las líneas
    siguientes.

    Su tarea es convertir ese reporte en un DataFrame de Pandas con una fila
    por clúster y las columnas:

    - `cluster`: número del clúster, como entero.
    - `cantidad_de_palabras_clave`: como entero.
    - `porcentaje_de_palabras_clave`: como número decimal; por ejemplo, el
      texto `15,9 %` debe quedar como `15.9`.
    - `principales_palabras_clave`: todas las palabras clave del clúster en un
      solo texto, separadas por una coma y un único espacio.

    Retorne el DataFrame.

    Ejemplo del formato de la respuesta (se omite la última columna):

           cluster  cantidad_de_palabras_clave  porcentaje_de_palabras_clave
        0        1                         105                          15.9
        1        2                         102                          15.4
        ...
    """
    lines = read_report_lines(INPUT_FILE)
    records = group_cluster_records(lines)
    clean_records = make_clean_records(records)
    return pd.DataFrame(clean_records, columns=COLUMNS)