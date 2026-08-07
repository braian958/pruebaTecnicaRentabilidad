from src.exporters.archivo import archivo

df = archivo()

def montos():
    # Reconciliados
    total = len(df)
    reconciliados = (df["Clasificacion"] == "RECONCILIADO").sum()
    porcentaje = (reconciliados / total) * 100 if total > 0 else 0

    # Diferencias de monto
    mask_diferencias = df["Observaciones"].str.startswith(
        "Diferencia de monto:",
        na=False
    )

    cantidad_diferencias = mask_diferencias.sum()

    total_diferencias = (
        df.loc[mask_diferencias, "Observaciones"]
        .str.replace("Diferencia de monto: ", "", regex=False)
        .astype(float)
        .abs()
        .sum()
    )

    return (
        reconciliados,
        total,
        porcentaje,
        cantidad_diferencias,
        total_diferencias
    )