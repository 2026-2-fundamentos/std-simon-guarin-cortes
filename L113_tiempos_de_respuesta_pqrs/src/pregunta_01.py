from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
INPUT_FOLDER = PROJECT_FOLDER / "data"
OUTPUT_FOLDER = PROJECT_FOLDER / "submission"

INPUT_FILES = {
    "letter": INPUT_FOLDER / "historical_requests_letter.csv.gz",
    "web": INPUT_FOLDER / "historical_requests_web.csv.gz",
}
MAX_BUSINESS_DAYS = 15

CHANNEL_COLUMNS = (
    "channel",
    "requests",
    "answered",
    "pending",
    "median_business_days",
    "on_time_rate",
)
YEARLY_COLUMNS = ("year", "channel", "requests", "pending", "on_time_rate")
ENTRY_DAY_COLUMNS = (
    "day_name",
    "requests",
    "median_calendar_days",
    "median_business_days",
)


def read_channel_requests(input_file, channel):
    """Read one channel file and drop identical rows."""
    requests = pd.read_csv(input_file, compression="gzip").drop_duplicates()
    requests["channel"] = channel
    return requests


def read_all_requests(input_files):
    """Read and concatenate the requests of every channel."""
    return pd.concat(
        (
            read_channel_requests(input_file, channel)
            for channel, input_file in input_files.items()
        ),
        ignore_index=True,
    )


def count_business_days(in_dates, out_dates):
    """Count weekdays after the entry date up to the answer date, inclusive."""
    answered = out_dates.notna()
    business_days = pd.Series(np.nan, index=in_dates.index)

    start = (in_dates[answered] + pd.Timedelta(days=1)).values.astype("datetime64[D]")
    end = (out_dates[answered] + pd.Timedelta(days=1)).values.astype("datetime64[D]")
    business_days[answered] = np.busday_count(start, end)

    return business_days


def add_response_measures(requests):
    """Add dates, response times and on-time flag to each request."""
    requests = requests.copy()
    requests["in_date"] = pd.to_datetime(requests["in_date"]).dt.normalize()
    requests["out_date"] = pd.to_datetime(requests["out_date"]).dt.normalize()

    requests["answered"] = requests["out_date"].notna()
    requests["pending"] = ~requests["answered"]
    requests["year"] = requests["in_date"].dt.year
    requests["weekday"] = requests["in_date"].dt.dayofweek
    requests["calendar_days"] = (requests["out_date"] - requests["in_date"]).dt.days
    requests["business_days"] = count_business_days(
        requests["in_date"], requests["out_date"]
    )
    requests["on_time"] = requests["answered"] & (
        requests["business_days"] <= MAX_BUSINESS_DAYS
    )
    return requests


def build_channel_summary(requests):
    """Summarize compliance by channel, in alphabetical order."""
    summary = requests.groupby("channel", as_index=False).agg(
        requests=("channel", "size"),
        answered=("answered", "sum"),
        pending=("pending", "sum"),
        median_business_days=("business_days", "median"),
        on_time_rate=("on_time", "mean"),
    )
    return summary.sort_values("channel").reset_index(drop=True).loc[:, CHANNEL_COLUMNS]


def build_yearly_summary(requests):
    """Summarize compliance by entry year and channel."""
    summary = requests.groupby(["year", "channel"], as_index=False).agg(
        requests=("channel", "size"),
        pending=("pending", "sum"),
        on_time_rate=("on_time", "mean"),
    )
    summary = summary.sort_values(["year", "channel"]).reset_index(drop=True)
    return summary.loc[:, YEARLY_COLUMNS]


def build_entry_day_summary(requests):
    """Summarize response times by entry weekday, from Monday to Sunday."""
    summary = requests.groupby("day_name", as_index=False).agg(
        weekday=("weekday", "min"),
        requests=("day_name", "size"),
        median_calendar_days=("calendar_days", "median"),
        median_business_days=("business_days", "median"),
    )
    summary = summary.sort_values("weekday").reset_index(drop=True)
    return summary.loc[:, ENTRY_DAY_COLUMNS]


def write_csv_tables(tables, output_folder):
    """Write each table as an uncompressed CSV without the Pandas index."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    for filename, table in tables.items():
        table.to_csv(output_folder / filename, index=False)


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Una entidad pública recibe peticiones, quejas, reclamos y sugerencias
    (PQRS) por dos canales, la página web y las cartas, y la ley le da 15 días
    hábiles para responder cada una. Su tarea es medir si la entidad cumple
    ese plazo.

    Los archivos `data/historical_requests_web.csv.gz` y
    `data/historical_requests_letter.csv.gz` tienen una fila por solicitud
    recibida entre 2016 y 2021 por cada canal, con su identificador
    (`record_id`), la fecha de entrada (`in_date`), el día de la semana de
    entrada (`day_name`) y la fecha de respuesta (`out_date`). Si `out_date`
    está vacía, la solicitud todavía no ha sido respondida.

    Tenga en cuenta lo siguiente:

    - Algunas solicitudes aparecen repetidas: elimine las filas idénticas
      dentro de cada canal, para contar cada solicitud una sola vez. Las
      filas sin `record_id` son solicitudes válidas.
    - Llame `letter` al canal de las cartas y `web` al de la página web.
    - Los días hábiles de respuesta son los días de lunes a viernes
      posteriores a la fecha de entrada, hasta la fecha de respuesta
      incluida. Por ejemplo, una solicitud que entra un viernes y se responde
      el lunes siguiente tardó 1 día hábil. No considere los festivos.
    - Los días calendario de respuesta son la diferencia entre la fecha de
      respuesta y la de entrada.
    - Una solicitud cumple el plazo si fue respondida en 15 días hábiles o
      menos. Una solicitud pendiente no ha cumplido el plazo.
    - `on_time_rate` es la proporción de solicitudes que cumplen el plazo,
      sobre el total de solicitudes, incluidas las pendientes.
    - Las medianas de días se calculan solamente con las solicitudes
      respondidas.

    Genere tres archivos en `submission/`, sin el índice de Pandas y con las
    columnas en el orden indicado:

    1. `channel_summary.csv`, con una fila por canal, en orden alfabético:
       `channel`, `requests`, `answered`, `pending`,
       `median_business_days` y `on_time_rate`.

    2. `yearly_summary.csv`, con una fila por año de entrada y canal,
       ordenada por año y luego por canal: `year`, `channel`, `requests`,
       `pending` y `on_time_rate`.

    3. `entry_day_summary.csv`, con una fila por día de entrada, de lunes a
       domingo, con los dos canales juntos: `day_name`, `requests`,
       `median_calendar_days` y `median_business_days`.

    Observe en el tercer archivo cómo cambia la lectura del tiempo de
    respuesta según se cuenten días calendario o días hábiles.

    La función también debe retornar las tres tablas, en el mismo orden.

    Ejemplo del formato de `channel_summary.csv`:

        channel,requests,answered,pending,median_business_days,on_time_rate
        letter,28138,...
        ...
    """
    requests = add_response_measures(read_all_requests(INPUT_FILES))

    channel_summary = build_channel_summary(requests)
    yearly_summary = build_yearly_summary(requests)
    entry_day_summary = build_entry_day_summary(requests)

    write_csv_tables(
        {
            "channel_summary.csv": channel_summary,
            "yearly_summary.csv": yearly_summary,
            "entry_day_summary.csv": entry_day_summary,
        },
        OUTPUT_FOLDER,
    )
    return channel_summary, yearly_summary, entry_day_summary


if __name__ == "__main__":
    pregunta_01()