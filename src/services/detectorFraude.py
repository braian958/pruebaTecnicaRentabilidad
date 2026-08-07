from src.services.clasificacion import clasificar_transacciones
from src.services.reconciliacion import resultado as datos_reconciliados
import pandas as pd
from itertools import combinations

VENTANA_PATRON_MINUTOS = 60

COL_BANCO_X = "Banco_x"
COL_BANCO_JSON = "banco"
COL_BANCO_Y = "Banco_y"


def reconciliar():
    df = clasificar_transacciones(datos_reconciliados)

    def calcular_monto_referencia(fila):
        montos = [fila["Monto_x"], fila["monto"], fila["Monto_y"]]
        montos = [m for m in montos if pd.notna(m)]
        if not montos:
            return None
        conteo = {}
        for m in montos:
            conteo[m] = conteo.get(m, 0) + 1
        maximo_conteo = max(conteo.values())
        candidatos = [m for m in conteo if conteo[m] == maximo_conteo]
        return max(candidatos)

    def calcular_fecha_referencia(fila):
        for f in (fila["Fecha_x"], fila["fecha"], fila["Fecha_y"]):
            if pd.notna(f):
                return f
        return None

    def calcular_banco_referencia(fila):
        for b in (fila[COL_BANCO_X], fila[COL_BANCO_JSON], fila[COL_BANCO_Y]):
            if pd.notna(b):
                return b
        return None

    df["Monto_Referencia"] = df.apply(calcular_monto_referencia, axis=1)
    df["Fecha_Referencia"] = pd.to_datetime(df.apply(calcular_fecha_referencia, axis=1))
    df["Banco_Referencia"] = df.apply(calcular_banco_referencia, axis=1)

    media = df["Monto_Referencia"].mean()
    desviacion = df["Monto_Referencia"].std()
    umbral = media + 3 * desviacion

    fraude_monto = df["Monto_Referencia"].notna() & (df["Monto_Referencia"] > umbral)
    fraude_hora = df["Fecha_Referencia"].notna() & (df["Fecha_Referencia"].dt.hour <= 5)
    fraude_no_autorizado = (
        df["ID_Transaccion"].isna() & df["Referencia"].isna() & df["transaccion_id"].notna()
    )
    fraude_patron = detectar_fraude_patron(df)

    df["Tipo_Fraude"] = construir_tipo_fraude(
        fraude_no_autorizado, fraude_monto, fraude_hora, fraude_patron
    )
    df["Nivel_Riesgo"] = calcular_nivel_riesgo(
        fraude_no_autorizado, fraude_monto, fraude_hora, fraude_patron
    )

    resultado = clasificar_transacciones(df)
    return resultado


def detectar_fraude_patron(df, ventana_minutos=VENTANA_PATRON_MINUTOS):
    es_patron = pd.Series(False, index=df.index)

    validas = df[
        df["Banco_Referencia"].notna()
        & df["Monto_Referencia"].notna()
        & df["Fecha_Referencia"].notna()
    ]

    for _, grupo in validas.groupby(["Banco_Referencia", "Monto_Referencia"]):
        if len(grupo) < 2:
            continue
        for i, j in combinations(grupo.index, 2):
            diferencia_min = abs(
                (df.at[i, "Fecha_Referencia"] - df.at[j, "Fecha_Referencia"]).total_seconds()
            ) / 60
            if diferencia_min <= ventana_minutos:
                es_patron.at[i] = True
                es_patron.at[j] = True

    return es_patron


def construir_tipo_fraude(fraude_no_autorizado, fraude_monto, fraude_hora, fraude_patron):
    resultado = []

    for i in range(len(fraude_no_autorizado)):
        etiquetas_fila = []

        if fraude_no_autorizado.iloc[i]:
            etiquetas_fila.append("FRAUDE_NO_AUTORIZADO")
        if fraude_monto.iloc[i]:
            etiquetas_fila.append("FRAUDE_MONTO")
        if fraude_hora.iloc[i]:
            etiquetas_fila.append("FRAUDE_HORA")
        if fraude_patron.iloc[i]:
            etiquetas_fila.append("FRAUDE_PATRON")

        if etiquetas_fila:
            resultado.append(";".join(etiquetas_fila))
        else:
            resultado.append(None)

    return pd.Series(resultado, index=fraude_no_autorizado.index)


def calcular_nivel_riesgo(fraude_no_autorizado, fraude_monto, fraude_hora, fraude_patron):
    """
    CRÍTICO: FRAUDE_NO_AUTORIZADO
    ALTO:    FRAUDE_MONTO
    MEDIO:   FRAUDE_HORA o FRAUDE_PATRON
    Vacío:   sin fraude
    Si una fila cumple varias condiciones, gana la de mayor severidad
    (CRÍTICO > ALTO > MEDIO).
    """
    resultado = []

    for i in range(len(fraude_no_autorizado)):
        if fraude_no_autorizado.iloc[i]:
            resultado.append("CRÍTICO")
        elif fraude_monto.iloc[i]:
            resultado.append("ALTO")
        elif fraude_hora.iloc[i] or fraude_patron.iloc[i]:
            resultado.append("MEDIO")
        else:
            resultado.append("")

    return pd.Series(resultado, index=fraude_no_autorizado.index)