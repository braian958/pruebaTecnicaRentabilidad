from pathlib import Path
import pandas as pd
import json
from src.loaders.csv_lectura import leer_csv


def extraer_datos_csv():

    df = leer_csv()

    print("Leyendo archivo csv")

    # =====================================================
    # CALCULAR RETENCIONES
    # =====================================================

    def calcular_retenciones(df):

        def procesar_fila(texto):

            if pd.isna(texto):
                return pd.Series([0.0, 0.0, 0.0])

            try:
                datos = json.loads(str(texto))
            except Exception:
                return pd.Series([0.0, 0.0, 0.0])

            iva = 0.0
            ica = 0.0
            fuente = 0.0

            for item in datos:

                entidad = item.get("financial_entity")

                if entidad == "iva":
                    iva += float(item.get("amount", 0))

                elif entidad == "ica":
                    ica += float(item.get("amount", 0))

                elif entidad == "fuente":
                    fuente += float(item.get("amount", 0))

            return pd.Series([
                iva + ica,
                fuente + iva,
                iva + ica + fuente
            ])

        df[
            [
                "Retencion_IVA_ICA",
                "Retencion_Fuente_IVA",
                "Retencion_IVA_ICA_Fuente"
            ]
        ] = df["Marca_JSON"].apply(procesar_fila)

        return df

    # =====================================================
    # EXTRAER MARCA
    # =====================================================

    def extraer_la_marca(texto):

        if pd.isna(texto):
            return None

        texto = str(texto).replace("\\", "")

        posicion = texto.lower().find("marca")

        if posicion == -1:
            return None

        texto = texto[posicion:]

        partes = texto.split(":")

        if len(partes) < 2:
            return None

        return partes[1].split('"')[1]

    # =====================================================
    # EXTRAER MONTO
    # =====================================================

    def extraer_el_monto(texto):

        if pd.isna(texto):
            return None

        texto = str(texto).replace("\\", "")

        posicion = texto.lower().find("monto")

        if posicion == -1:
            return None

        texto = texto[posicion:]

        partes = texto.split(":", 1)

        if len(partes) < 2:
            return None

        monto = partes[1].strip()

        if monto.startswith('"'):
            monto = monto.split('"')[1]
        else:
            monto = monto.split(",")[0]
            monto = monto.split("}")[0]

        monto = monto.replace("COP", "")
        monto = monto.replace("$", "")
        monto = monto.replace(" ", "")
        monto = monto.replace(".", "")
        monto = monto.replace(",", ".")

        try:
            return float(monto)
        except ValueError:
            return None

    # =====================================================
    # EJECUCIÓN
    # =====================================================

    # Guardar el JSON original de la columna Marca
    df["Marca_JSON"] = df["Marca"]

    # Calcular retenciones
    df = calcular_retenciones(df)

    print("Calculando retenciones")

    # Extraer la marca comercial
    df["Marca"] = df["Marca_JSON"].apply(extraer_la_marca)

    print("Extrayendo marcas")

    # Eliminar la columna temporal
    df.drop(columns=["Marca_JSON"], inplace=True)

    # Extraer monto
    df["Monto"] = df["Monto"].apply(extraer_el_monto)

    print("Extrayendo montos")

    return df