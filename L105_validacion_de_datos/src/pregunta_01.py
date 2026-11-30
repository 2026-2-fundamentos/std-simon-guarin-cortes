import json
import re
from pathlib import Path

import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_FOLDER / "data" / "ventas.csv.gz"
OUTPUT_FILE = PROJECT_FOLDER / "submission" / "data_quality_report.json"

REQUIRED_COLUMNS = (
    "supplier_id",
    "supplier",
    "country",
    "city",
    "purchase_date",
    "amount",
    "discount",
    "weight",
    "units",
    "unit_price",
    "contact_email",
)
MISSING_VALUES = ("", "N/A")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_header(header):
    """Return a header in lowercase, without BOM and with '_' for spaces."""
    header = header.replace("\ufeff", "").strip().lower()
    return re.sub(r"\s+", "_", header)


def read_raw_data(input_file):
    """Read the CSV file keeping every value exactly as text."""
    data = pd.read_csv(
        input_file,
        compression="gzip",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8",
    )
    data.columns = [normalize_header(column) for column in data.columns]
    return data


def is_missing(series):
    """Mark empty cells and cells with 'N/A' as missing."""
    return series.str.strip().isin(MISSING_VALUES)


def get_present_values(data, column):
    """Return the non-missing values of a column, or an empty series."""
    if column not in data.columns:
        return pd.Series(dtype=str)
    series = data[column]
    return series[~is_missing(series)]


def count_duplicate_supplier_ids(data):
    """Count every row whose supplier_id appears more than once."""
    supplier_ids = get_present_values(data, "supplier_id")
    return int(supplier_ids.duplicated(keep=False).sum())


def count_missing_values(data):
    """Count missing values for each column of the file."""
    return {column: int(is_missing(data[column]).sum()) for column in data.columns}


def count_invalid_emails(data):
    """Count emails that do not match usuario@dominio.extension."""
    emails = get_present_values(data, "contact_email")
    return int((~emails.apply(lambda email: bool(EMAIL_PATTERN.match(email)))).sum())


def count_invalid_units(data):
    """Count numeric units that are not positive integers."""
    units = pd.to_numeric(get_present_values(data, "units").str.strip(), errors="coerce")
    units = units.dropna()
    return int((~((units > 0) & (units % 1 == 0))).sum())


def get_country_values(data):
    """Return the distinct country values exactly as written in the file."""
    return sorted(get_present_values(data, "country").unique().tolist())


def build_quality_report(data):
    """Build the data quality report without modifying the data."""
    columns = set(data.columns)

    return {
        "row_count": int(len(data)),
        "column_count": int(len(data.columns)),
        "missing_required_columns": sorted(set(REQUIRED_COLUMNS) - columns),
        "unexpected_columns": sorted(columns - set(REQUIRED_COLUMNS)),
        "duplicate_row_count": int(data.duplicated().sum()),
        "duplicate_supplier_id_row_count": count_duplicate_supplier_ids(data),
        "missing_value_count_by_column": count_missing_values(data),
        "invalid_email_count": count_invalid_emails(data),
        "invalid_unit_count": count_invalid_units(data),
        "country_values": get_country_values(data),
    }


def write_json_report(report, output_file):
    """Write the report as UTF-8 JSON, creating the destination folder."""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


def main():
    """
    Antes de limpiar o analizar un conjunto de datos, un analista debe
    documentar qué problemas tiene. En este laboratorio usted no va a limpiar
    `data/ventas.csv.gz`: va a construir un reporte de calidad que deje evidencia
    de sus problemas, tal como están en el archivo.

    Lea `data/ventas.csv.gz` sin modificar sus valores. Para trabajar con los
    encabezados, normalícelos: páselos a minúsculas, elimine los espacios al
    inicio y al final (y cualquier marca BOM) y reemplace los espacios
    internos por `_`. Las columnas requeridas son `supplier_id`, `supplier`,
    `country`, `city`, `purchase_date`, `amount`, `discount`, `weight`,
    `units`, `unit_price` y `contact_email`.

    Escriba el reporte en `submission/data_quality_report.json` con estas
    claves:

    - `row_count`: cantidad de filas de datos.
    - `column_count`: cantidad de columnas.
    - `missing_required_columns`: lista ordenada de columnas requeridas que no
      están en el archivo.
    - `unexpected_columns`: lista ordenada de columnas del archivo que no son
      requeridas.
    - `duplicate_row_count`: cantidad de filas idénticas a una fila anterior.
    - `duplicate_supplier_id_row_count`: cantidad de filas cuyo `supplier_id`
      aparece más de una vez (cuente todas esas filas, no solo las
      repetidas).
    - `missing_value_count_by_column`: diccionario con la cantidad de valores
      faltantes de cada columna. Considere faltantes las celdas vacías y las
      que contienen `N/A`.
    - `invalid_email_count`: cantidad de valores de `contact_email` que no
      tienen la forma `usuario@dominio.extension`.
    - `invalid_unit_count`: cantidad de valores numéricos de `units` que no son
      enteros positivos. Los valores faltantes no se cuentan aquí.
    - `country_values`: lista ordenada de los valores distintos de `country`,
      escritos exactamente como aparecen en el archivo.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "row_count": 103,
          "column_count": 11,
          "missing_required_columns": [],
          ...
          "country_values": [" Colombia ", "CO", ...]
        }
    """
    data = read_raw_data(INPUT_FILE)
    report = build_quality_report(data)
    write_json_report(report, OUTPUT_FILE)
    return report

if __name__ == "__main__":
    main()