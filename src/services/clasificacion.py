from src.services.reconciliacion import resultado

df = resultado

def clasificar_transacciones(df):
    df["Clasificacion"] = ""
    df["Observaciones"] = ""

    condicion_reconciliado = (
        (df["Monto_x"] == df["monto"]) &
        (df["Monto_x"] == df["Monto_y"]) &
        (df["Estado_y"] == "CONTABILIZADO")
    )

    condicion_dis_monto = (
        ((df["Monto_x"] != df["monto"]) & df["Monto_x"].notna() & df["monto"].notna()) |
        ((df["Monto_x"] != df["Monto_y"]) & df["Monto_x"].notna() & df["Monto_y"].notna()) |
        ((df["monto"] != df["Monto_y"]) & df["monto"].notna() & df["Monto_y"].notna())
    )

    diferencia = df[["Monto_x", "monto", "Monto_y"]].max(axis=1) - df[["Monto_x", "monto", "Monto_y"]].min(axis=1)

    condicion_dis_estado = df["Estado_y"].isin(["PENDIENTE", "RECHAZADO"])

    condicion_json = df["transaccion_id"].isna()
    condicion_sql = df["Referencia"].isna()
    condicion_no_autorizado = df["Referencia"].isna() & df["ID_Transaccion"].isna()

    df.loc[condicion_json, "Clasificacion"] = "NO_ENCONTRADO_EN_JSON"
    df.loc[condicion_sql, "Clasificacion"] = "NO_CONTABILIZADO"
    df.loc[condicion_no_autorizado, "Clasificacion"] = "NO_AUTORIZADO"

    df.loc[condicion_reconciliado, "Clasificacion"] = "RECONCILIADO"
    df.loc[condicion_dis_monto, "Clasificacion"] = "DISCREPANCIA_MONTO"
    df.loc[condicion_dis_estado, "Clasificacion"] = "DISCREPANCIA_ESTADO"
    df.loc[condicion_dis_estado, "Observaciones"] = ("Estado CSV: " + df["Estado_x"].astype(str) +", JSON: " + df["estado"].astype(str))
    df.loc[condicion_dis_monto, "Observaciones"] = "Diferencia de monto: " + diferencia.astype(str)
    return df