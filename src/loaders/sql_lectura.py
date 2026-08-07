from pathlib import Path
import pandas as pd
import sqlite3

def leer_sql():

    ruta_db = Path(__file__).resolve().parents[2] / "datos" / "reconciliacion_pagos.db"

    conexion = sqlite3.connect(ruta_db)

    df_bd = pd.read_sql(
    """
    SELECT
        ID,
        Referencia,
        Monto,
        Fecha,
        Centro_Costo,
        Estado,
        Banco,
        Marca,
        FechaCreacion
    FROM Contabilizaciones
    """,
    conexion
    )

    print(df_bd.head())
    return(df_bd)