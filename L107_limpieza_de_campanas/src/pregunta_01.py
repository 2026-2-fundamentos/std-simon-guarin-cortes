from pathlib import Path

import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
INPUT_FOLDER = PROJECT_FOLDER / "data"
OUTPUT_FOLDER = PROJECT_FOLDER / "submission"
INPUT_PATTERN = "bank-marketing-campaing-*.csv.gz"

CLIENT_COLUMNS = (
    "client_id",
    "age",
    "job",
    "marital",
    "education",
    "credit_default",
    "mortgage",
)
CAMPAIGN_COLUMNS = (
    "client_id",
    "number_contacts",
    "contact_duration",
    "previous_campaign_contacts",
    "previous_outcome",
    "campaign_outcome",
    "last_contact_date",
)
ECONOMICS_COLUMNS = (
    "client_id",
    "cons_price_idx",
    "euribor_three_months",
)
CAMPAIGN_YEAR = 2022


def read_campaign_files(input_folder):
    """Read and concatenate every compressed campaign file."""
    files = sorted(Path(input_folder).glob(INPUT_PATTERN))

    if not files:
        raise ValueError("No se encontraron archivos de la campaña en data/.")

    data = pd.concat(
        (pd.read_csv(file, compression="gzip") for file in files),
        ignore_index=True,
    )
    return data.loc[:, ~data.columns.str.startswith("Unnamed")]


def to_binary(series, positive_value):
    """Return 1 when the value equals positive_value and 0 otherwise."""
    return (series == positive_value).astype(int)


def build_client_table(data):
    """Clean the client columns."""
    client = data.loc[:, CLIENT_COLUMNS].copy()
    client["job"] = (
        client["job"]
        .str.replace(".", "", regex=False)
        .str.replace("-", "_", regex=False)
    )
    client["education"] = (
        client["education"]
        .str.replace(".", "_", regex=False)
        .replace("unknown", pd.NA)
    )
    client["credit_default"] = to_binary(client["credit_default"], "yes")
    client["mortgage"] = to_binary(client["mortgage"], "yes")
    return client


def build_last_contact_date(data):
    """Build the contact date from month and day using the campaign year."""
    text_dates = (
        f"{CAMPAIGN_YEAR}-"
        + data["month"].astype(str).str.strip()
        + "-"
        + data["day"].astype(str).str.strip()
    )
    dates = pd.to_datetime(text_dates, format="%Y-%b-%d")
    return dates.dt.strftime("%Y-%m-%d")


def build_campaign_table(data):
    """Clean the campaign columns."""
    campaign = data.copy()
    campaign["previous_outcome"] = to_binary(campaign["previous_outcome"], "success")
    campaign["campaign_outcome"] = to_binary(campaign["campaign_outcome"], "yes")
    campaign["last_contact_date"] = build_last_contact_date(campaign)
    return campaign.loc[:, CAMPAIGN_COLUMNS]


def build_economics_table(data):
    """Select the economic context columns."""
    return data.loc[:, ECONOMICS_COLUMNS].copy()


def write_csv_tables(tables, output_folder):
    """Write each table as an uncompressed CSV without the Pandas index."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    for filename, table in tables.items():
        table.to_csv(output_folder / filename, index=False)


def clean_campaign_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Los datos de una campaña de mercadeo bancario llegaron repartidos en diez
    archivos comprimidos, `data/bank-marketing-campaing-*.csv.gz`, con
    información mezclada del cliente, de la campaña y del contexto económico.
    Su tarea es leerlos directamente desde los archivos comprimidos, sin
    descomprimirlos a mano, y separarlos en tres tablas limpias.

    Guarde cada tabla como un CSV sin comprimir en `submission/`, sin el índice
    de Pandas y con las columnas en el orden indicado:

    1. `client.csv`: `client_id`, `age`, `job`, `marital`, `education`,
       `credit_default` y `mortgage`.
       - En `job`, elimine los puntos y cambie los guiones por guiones bajos.
       - En `education`, cambie los puntos por guiones bajos y deje el valor
         `unknown` como faltante.
       - En `credit_default` y `mortgage`, escriba 1 si el valor es `yes` y 0
         en cualquier otro caso.

    2. `campaign.csv`: `client_id`, `number_contacts`, `contact_duration`,
       `previous_campaign_contacts`, `previous_outcome`, `campaign_outcome` y
       `last_contact_date`.
       - En `previous_outcome`, escriba 1 si el valor es `success` y 0 en
         cualquier otro caso.
       - En `campaign_outcome`, escriba 1 si el valor es `yes` y 0 en
         cualquier otro caso.
       - Construya `last_contact_date` a partir de las columnas `month` y
         `day`, usando el año 2022 y el formato `AAAA-MM-DD`.

    3. `economics.csv`: `client_id`, `cons_price_idx` y
       `euribor_three_months`.

    La función también debe retornar las tres tablas, en el orden `client`,
    `campaign` y `economics`.

    Ejemplo del formato de `campaign.csv`:

        client_id,number_contacts,contact_duration,...,last_contact_date
        0,1,261,...,2022-05-13
        ...
    """
    data = read_campaign_files(INPUT_FOLDER)

    client = build_client_table(data)
    campaign = build_campaign_table(data)
    economics = build_economics_table(data)

    write_csv_tables(
        {
            "client.csv": client,
            "campaign.csv": campaign,
            "economics.csv": economics,
        },
        OUTPUT_FOLDER,
    )
    return client, campaign, economics


if __name__ == "__main__":
    clean_campaign_data()