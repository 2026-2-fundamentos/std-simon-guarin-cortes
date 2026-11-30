import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def build_cohort_analysis() -> pd.DataFrame:
    """
    Una tienda quiere saber si sus clientes vuelven a comprar después de su
    primera compra. Para responder, agrupe a los clientes en cohortes según
    el mes de su primera compra y mida, mes a mes, qué proporción de cada
    cohorte vuelve a comprar. Use `data/sales.csv.gz`, que tiene una fila por
    orden con su cliente (`CustomerID`) y su fecha (`OrderDate`).

    Use estas definiciones:

    - `cohort_month`: el mes de la primera compra del cliente, escrito como
      `AAAA-MM`.
    - `period_index`: los meses transcurridos desde `cohort_month`; es 0 en el
      mes de la primera compra, 1 en el mes siguiente, y así sucesivamente.
    - `active_customers`: la cantidad de clientes distintos de la cohorte que
      compraron en ese período.
    - `cohort_size`: la cantidad de clientes de la cohorte, es decir, sus
      clientes activos en el período 0.
    - `retention_rate`: `active_customers` sobre `cohort_size`.

    Genere dos archivos en `submission/`:

    1. `cohort_retention.csv`, sin el índice de Pandas, con las columnas
       `cohort_month`, `period_index`, `active_customers`, `cohort_size` y
       `retention_rate`, y una fila por cada combinación cohorte–período
       observada, ordenadas por cohorte y período.

    2. `cohort_retention_heatmap.png`, un mapa de calor de `retention_rate`
       con una fila por cohorte (eje vertical) y una columna por período
       (eje horizontal). Muestre los valores como porcentajes. Los períodos
       que todavía no se pueden observar para una cohorte no significan
       retención cero: déjelos vacíos en el mapa.

    La función también debe retornar la tabla de retención.

    Ejemplo del formato de `cohort_retention.csv`:

        cohort_month,period_index,active_customers,cohort_size,retention_rate
        2022-01,0,100,100,1.0
        2022-01,1,26,100,0.26
        ...
    """
    # Cargar los datos
    df = pd.read_csv("data/sales.csv.gz", parse_dates=["OrderDate"])

    # Asignar mes de compra y cohorte de cada cliente
    df["order_month"] = df["OrderDate"].dt.to_period("M")
    df["cohort"] = df.groupby("CustomerID")["order_month"].transform("min")
    df["period_index"] = (df["order_month"] - df["cohort"]).apply(lambda x: x.n)

    # Contar clientes activos por cohorte y período
    retention = (
        df.groupby(["cohort", "period_index"])["CustomerID"]
        .nunique()
        .reset_index(name="active_customers")
    )

    # Calcular tamaño de cohorte y tasa de retención
    tamanos = retention[retention["period_index"] == 0].set_index("cohort")[
        "active_customers"
    ]
    retention["cohort_size"] = retention["cohort"].map(tamanos)
    retention["retention_rate"] = (
        retention["active_customers"] / retention["cohort_size"]
    )
    retention["cohort_month"] = retention["cohort"].astype(str)
    retention = retention.sort_values(["cohort_month", "period_index"])[
        [
            "cohort_month",
            "period_index",
            "active_customers",
            "cohort_size",
            "retention_rate",
        ]
    ].reset_index(drop=True)

    # Guardar la tabla de retención
    os.makedirs("submission", exist_ok=True)
    retention.to_csv("submission/cohort_retention.csv", index=False)

    # Construir y guardar el mapa de calor
    matriz = retention.pivot(
        index="cohort_month", columns="period_index", values="retention_rate"
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    imagen = ax.imshow(np.ma.masked_invalid(matriz.values), cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(matriz.columns)))
    ax.set_xticklabels(matriz.columns)
    ax.set_yticks(range(len(matriz.index)))
    ax.set_yticklabels(matriz.index)
    for i in range(matriz.shape[0]):
        for j in range(matriz.shape[1]):
            valor = matriz.iat[i, j]
            if pd.notna(valor):
                ax.text(
                    j,
                    i,
                    f"{valor:.0%}",
                    ha="center",
                    va="center",
                    color="white" if valor > 0.5 else "black",
                    fontsize=9,
                )
    ax.set_xlabel("Meses desde la primera compra")
    ax.set_ylabel("Cohorte (mes de primera compra)")
    ax.set_title("Retención de clientes por cohorte")
    fig.colorbar(imagen, ax=ax, format=matplotlib.ticker.PercentFormatter(1.0))
    fig.tight_layout()
    fig.savefig("submission/cohort_retention_heatmap.png", dpi=150)
    plt.close(fig)

    return retention


if __name__ == "__main__":
    print(build_cohort_analysis())
