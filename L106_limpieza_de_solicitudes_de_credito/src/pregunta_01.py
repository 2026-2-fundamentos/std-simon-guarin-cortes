import pandas as pd
import os

def pregunta_01():
    """
    El archivo `data/solicitudes_de_credito.csv.gz` contiene las solicitudes de
    un programa de crédito, pero llegó sucio: tiene una columna de índice que
    no pertenece a los datos, registros duplicados, registros incompletos y
    valores que representan lo mismo escritos de formas distintas en los
    campos de texto, las fechas, el estrato y el monto.

    Su tarea es limpiarlo y guardar el resultado en
    `submission/solicitudes_de_credito.csv`, usando punto y coma (`;`) como
    separador y sin el índice de Pandas.

    El archivo limpio debe cumplir lo siguiente:

    - Contiene solamente las nueve columnas `sexo`, `tipo_de_emprendimiento`,
      `idea_negocio`, `barrio`, `estrato`, `comuna_ciudadano`,
      `fecha_de_beneficio`, `monto_del_credito` y `línea_credito`, en ese
      orden.
    - Los campos de texto están en minúsculas y sus palabras separadas por
      espacios.
    - `estrato` y `monto_del_credito` son números enteros, sin símbolos ni
      separadores de miles.
    - Todas las fechas de `fecha_de_beneficio` usan un mismo formato, por
      ejemplo `AAAA-MM-DD`.
    - No hay registros incompletos. La única excepción es
      `comuna_ciudadano`: sus valores faltantes son parte de los datos
      originales y deben conservarse.
    - No hay registros duplicados.

    Ejemplo del formato del archivo:

        sexo;tipo_de_emprendimiento;idea_negocio;barrio;estrato;...
        femenino;comercio;almacen de ropa en;los cerros el vergel;2;...
        ...
    """
    # Cargar los datos
    df = pd.read_csv("data/solicitudes_de_credito.csv.gz", sep=";")

    # Eliminar la columna de índice sobrante
    df = df.drop(columns="Unnamed: 0")

    # Normalizar los campos de texto
    columnas_texto = ["sexo", "tipo_de_emprendimiento", "idea_negocio", "barrio", "línea_credito"]
    for col in columnas_texto:
        df[col] = df[col].str.lower().str.replace("-", " ").str.strip()

    # Limpiar el monto y convertirlo a entero
    df["monto_del_credito"] = df["monto_del_credito"].str.replace("$", "", regex=False).str.replace(",","").str.strip().astype(float).astype(int)

    # Convertir el estrato a entero
    df["estrato"] = df["estrato"].astype(int)

    # Unificar el formato de las fechas
    fecha_dma = pd.to_datetime(df["fecha_de_beneficio"], format="%d/%m/%Y", errors="coerce")
    fecha_amd = pd.to_datetime(df["fecha_de_beneficio"], format="%Y/%m/%d", errors="coerce")
    df["fecha_de_beneficio"] = fecha_dma.fillna(fecha_amd)

    # Eliminar registros incompletos, excepto por comuna_ciudadano
    columnas_necesarias =[]
    for c in df.columns:
        if c!= "comuna_ciudadano":
            columnas_necesarias.append(c)

    df = df.dropna(subset=columnas_necesarias)

    # Eliminar registros duplicados
    df = df.drop_duplicates()

    # Guardar el archivo limpio
    os.makedirs("submission", exist_ok=True)
    df.to_csv("submission/solicitudes_de_credito.csv", sep=";", index=False)

