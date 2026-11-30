import os

import numpy as np
import pandas as pd


# Calcula las métricas de rentabilidad de un grupo de líneas
def resumir(grupo):
    perdidas = grupo["Profit"] < 0
    return pd.Series(
        {
            "lines": len(grupo),
            "sales": grupo["Sales"].sum(),
            "profit": grupo["Profit"].sum(),
            "profit_margin": grupo["Profit"].sum() / grupo["Sales"].sum(),
            "loss_lines": perdidas.sum(),
            "loss_line_rate": perdidas.mean(),
            "lost_profit": -grupo.loc[perdidas, "Profit"].sum(),
        }
    )


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Una cadena de suministros de oficina vende mucho, pero la gerencia
    sospecha que parte de esas ventas no deja utilidad. El archivo
    `data/superstore_orders.csv.gz` tiene una fila por línea de pedido, con
    el número de pedido (`Order ID`), las ventas (`Sales`), la utilidad
    (`Profit`), el descuento aplicado (`Discount`, como proporción), el
    segmento del cliente (`Customer Segment`) y la categoría del producto
    (`Product Category`). Una utilidad negativa significa que la línea se
    vendió con pérdida.

    Use estas definiciones:

    - Margen (`profit_margin`): utilidad sobre ventas.
    - Línea con pérdida: una línea cuya utilidad es negativa.
    - `loss_line_rate`: la proporción de líneas con pérdida.
    - `lost_profit`: la suma de las pérdidas de las líneas con pérdida,
      escrita como número positivo.
    - Rango de descuento (`discount_band`): `0%` si no hubo descuento,
      `1%-5%` si fue mayor que 0 y hasta 5 %, `6%-10%` si fue mayor que 5 % y
      hasta 10 %, y `más de 10%` en otro caso.

    Genere tres archivos en `submission/`, sin el índice de Pandas y con las
    columnas en el orden indicado:

    1. `profitability_summary.csv`, con una sola fila: `lines` (cantidad de
       líneas), `orders` (pedidos distintos), `sales`, `profit`,
       `profit_margin`, `loss_lines` (cantidad de líneas con pérdida),
       `loss_line_rate` y `lost_profit`.

    2. `discount_summary.csv`, con una fila por rango de descuento, en el
       orden en que se definieron arriba: `discount_band`, `lines`, `sales`,
       `profit`, `profit_margin`, `loss_line_rate` y `lost_profit`.

    3. `priority_segments.csv`, con los cinco segmentos segmento–categoría
       que más utilidad pierden: `Customer Segment`, `Product Category`,
       `lines`, `sales`, `profit`, `profit_margin` y `lost_profit`. Considere
       solamente segmentos con al menos 100 líneas y ordénelos por
       `lost_profit` de mayor a menor.

    La función también debe retornar las tres tablas, en el mismo orden.

    Ejemplo del formato de `discount_summary.csv`:

        discount_band,lines,sales,profit,profit_margin,loss_line_rate,...
        0%,166,170539.05,29472.3789,0.1728,0.488,...
        ...
    """
    # Cargar los datos
    df = pd.read_csv(
        "data/superstore_orders.csv.gz",
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
    )

    # Resumen general de rentabilidad
    resumen = resumir(df)
    profitability = pd.DataFrame(
        [
            {
                "lines": int(resumen["lines"]),
                "orders": df["Order ID"].nunique(),
                "sales": resumen["sales"],
                "profit": resumen["profit"],
                "profit_margin": resumen["profit_margin"],
                "loss_lines": int(resumen["loss_lines"]),
                "loss_line_rate": resumen["loss_line_rate"],
                "lost_profit": resumen["lost_profit"],
            }
        ]
    )

    # Resumen por rango de descuento
    bandas = ["0%", "1%-5%", "6%-10%", "más de 10%"]
    df["discount_band"] = pd.cut(
        df["Discount"].round(4),
        bins=[-np.inf, 0, 0.05, 0.10, np.inf],
        labels=bandas,
    ).astype(str)
    discounts = (
        df.groupby("discount_band")
        .apply(resumir, include_groups=False)
        .reindex(bandas)
        .reset_index()
    )
    discounts["lines"] = discounts["lines"].astype(int)
    discounts = discounts[
        [
            "discount_band",
            "lines",
            "sales",
            "profit",
            "profit_margin",
            "loss_line_rate",
            "lost_profit",
        ]
    ]

    # Segmentos que más utilidad pierden
    segments = (
        df.groupby(["Customer Segment", "Product Category"])
        .apply(resumir, include_groups=False)
        .reset_index()
    )
    segments["lines"] = segments["lines"].astype(int)
    segments = (
        segments[segments["lines"] >= 100]
        .sort_values("lost_profit", ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    segments = segments[
        [
            "Customer Segment",
            "Product Category",
            "lines",
            "sales",
            "profit",
            "profit_margin",
            "lost_profit",
        ]
    ]

    # Guardar los resultados
    os.makedirs("submission", exist_ok=True)
    profitability.to_csv("submission/profitability_summary.csv", index=False)
    discounts.to_csv("submission/discount_summary.csv", index=False)
    segments.to_csv("submission/priority_segments.csv", index=False)

    return profitability, discounts, segments


if __name__ == "__main__":
    for tabla in pregunta_01():
        print(tabla)
