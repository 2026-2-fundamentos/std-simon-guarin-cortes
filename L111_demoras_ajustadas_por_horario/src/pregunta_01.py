from pathlib import Path

import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_FOLDER / "data" / "flights_by_carrier_day_hour.csv.gz"
OUTPUT_FOLDER = PROJECT_FOLDER / "submission"

HOUR = "scheduled_departure_hour"
AIRLINE = "reporting_airline"
OPERATED = "operated_flights"
DELAYED = "delayed_departure_15_flights"
MIN_OPERATED_FLIGHTS = 100_000

HOURLY_COLUMNS = (HOUR, OPERATED, DELAYED, "delay_rate")
CARRIER_COLUMNS = (
    AIRLINE,
    OPERATED,
    DELAYED,
    "delay_rate",
    "expected_delayed_flights",
    "observed_to_expected_ratio",
    "crude_rank",
    "adjusted_rank",
)


def read_flights(input_file):
    """Read the compressed flights file with the columns needed."""
    return pd.read_csv(
        input_file,
        compression="gzip",
        usecols=[HOUR, AIRLINE, OPERATED, DELAYED],
    )


def build_hourly_delay_rates(flights):
    """Compute the national delay rate for each scheduled departure hour."""
    hourly = flights.groupby(HOUR, as_index=False)[[OPERATED, DELAYED]].sum()
    hourly["delay_rate"] = hourly[DELAYED] / hourly[OPERATED]
    return hourly.sort_values(HOUR).reset_index(drop=True).loc[:, HOURLY_COLUMNS]


def compute_expected_delays(flights, hourly):
    """Sum, per airline, its operated flights times the national hourly rate."""
    carrier_hour = flights.groupby([AIRLINE, HOUR], as_index=False)[OPERATED].sum()
    carrier_hour = carrier_hour.merge(hourly[[HOUR, "delay_rate"]], on=HOUR)
    carrier_hour["expected_delayed_flights"] = (
        carrier_hour[OPERATED] * carrier_hour["delay_rate"]
    )
    return carrier_hour.groupby(AIRLINE, as_index=False)["expected_delayed_flights"].sum()


def rank_worst_first(series):
    """Rank values so that 1 is the highest value."""
    return series.rank(ascending=False, method="min").astype(int)


def build_carrier_adjusted_delays(flights, hourly):
    """Compare crude and schedule-adjusted delay rankings by airline."""
    carriers = flights.groupby(AIRLINE, as_index=False)[[OPERATED, DELAYED]].sum()
    carriers["delay_rate"] = carriers[DELAYED] / carriers[OPERATED]
    carriers = carriers.merge(compute_expected_delays(flights, hourly), on=AIRLINE)
    carriers["observed_to_expected_ratio"] = (
        carriers[DELAYED] / carriers["expected_delayed_flights"]
    )

    carriers = carriers[carriers[OPERATED] >= MIN_OPERATED_FLIGHTS].copy()
    carriers["crude_rank"] = rank_worst_first(carriers["delay_rate"])
    carriers["adjusted_rank"] = rank_worst_first(carriers["observed_to_expected_ratio"])

    carriers = carriers.sort_values("adjusted_rank").reset_index(drop=True)
    return carriers.loc[:, CARRIER_COLUMNS]


def write_csv_tables(tables, output_folder):
    """Write each table as an uncompressed CSV without the Pandas index."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    for filename, table in tables.items():
        table.to_csv(output_folder / filename, index=False)


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Una autoridad aeronáutica publica cada año un ranking de aerolíneas según
    su tasa de demora, y algunas aerolíneas se quejan de que es injusto: las
    demoras se acumulan a lo largo del día, de modo que una aerolínea con
    muchos vuelos en la tarde y la noche parece peor aunque opere igual de
    bien que las demás. Su tarea es construir un ranking que tenga en cuenta
    la mezcla de horarios de cada aerolínea.

    El archivo `data/flights_by_carrier_day_hour.csv.gz` tiene los vuelos
    nacionales entre 2006 y 2008, agregados por año, mes, día de la semana,
    hora programada de salida (`scheduled_departure_hour`) y aerolínea
    (`reporting_airline`). Use las columnas `operated_flights` (vuelos
    operados) y `delayed_departure_15_flights` (vuelos que salieron con 15
    minutos o más de demora).

    Siga estos pasos:

    1. Calcule la tasa nacional de demora de cada hora programada de salida:
       vuelos demorados sobre vuelos operados, con todas las aerolíneas
       juntas.
    2. Para cada aerolínea, calcule las demoras esperadas: en cada hora,
       multiplique sus vuelos operados por la tasa nacional de esa hora, y
       sume sobre todas las horas. Son las demoras que tendría si en cada hora
       se comportara como el promedio nacional.
    3. Divida las demoras observadas entre las esperadas. Un valor mayor que 1
       significa que la aerolínea se demora más de lo que explican sus
       horarios.

    Genere dos archivos en `submission/`, sin el índice de Pandas y con las
    columnas en el orden indicado:

    1. `hourly_delay_rates.csv`, con una fila por hora, de 0 a 23:
       `scheduled_departure_hour`, `operated_flights`,
       `delayed_departure_15_flights` y `delay_rate`.

    2. `carrier_adjusted_delays.csv`, con una fila por aerolínea:
       `reporting_airline`, `operated_flights`,
       `delayed_departure_15_flights`, `delay_rate` (la tasa sin ajustar),
       `expected_delayed_flights`, `observed_to_expected_ratio`, `crude_rank`
       y `adjusted_rank`. Incluya solamente aerolíneas con al menos 100 000
       vuelos operados. `crude_rank` es la posición según `delay_rate` y
       `adjusted_rank` la posición según `observed_to_expected_ratio`; en
       ambos, 1 es la peor aerolínea. Ordene la tabla por `adjusted_rank`.

    Compare los dos rankings: las aerolíneas que cambian de posición son las
    que el ranking sin ajustar juzga mal por sus horarios.

    La función también debe retornar las dos tablas, en el mismo orden.

    Ejemplo del formato de `carrier_adjusted_delays.csv`:

        reporting_airline,operated_flights,...,crude_rank,adjusted_rank
        EV,819223,...,1,1
        ...
    """
    flights = read_flights(INPUT_FILE)
    hourly = build_hourly_delay_rates(flights)
    carriers = build_carrier_adjusted_delays(flights, hourly)

    write_csv_tables(
        {
            "hourly_delay_rates.csv": hourly,
            "carrier_adjusted_delays.csv": carriers,
        },
        OUTPUT_FOLDER,
    )
    return hourly, carriers


if __name__ == "__main__":
    pregunta_01()