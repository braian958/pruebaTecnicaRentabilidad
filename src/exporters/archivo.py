import numpy as np
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

from src.services.normalizador import normalizador


# ---------------------------------------------------------------------
# Estilos de la hoja
# ---------------------------------------------------------------------
def estilizar_excel(ruta_salida: Path, hoja: str = "Sheet1"):
    wb = load_workbook(ruta_salida)
    ws = wb[wb.sheetnames[0]] if hoja not in wb.sheetnames else wb[hoja]

    # --- Renombrar la hoja -------------------------------------------------
    ws.title = "Reconciliacion"

    max_fila = ws.max_row
    max_col = ws.max_column

    # --- Paleta ---------------------------------------------------------
    COLOR_HEADER_FONDO = "1F4E78"   # azul oscuro
    COLOR_HEADER_TEXTO = "FFFFFF"
    COLOR_FILA_PAR = "F2F6FA"       # azul muy claro (zebra)
    COLOR_SI = "C6EFCE"             # verde claro
    COLOR_SI_TEXTO = "006100"
    COLOR_NO = "FFC7CE"             # rojo claro
    COLOR_NO_TEXTO = "9C0006"
    COLOR_BORDE = "B7C6D9"

    fuente_base = "Arial"

    borde_fino = Border(
        left=Side(style="thin", color=COLOR_BORDE),
        right=Side(style="thin", color=COLOR_BORDE),
        top=Side(style="thin", color=COLOR_BORDE),
        bottom=Side(style="thin", color=COLOR_BORDE),
    )

    # --- Encabezado -------------------------------------------------------
    for col in range(1, max_col + 1):
        celda = ws.cell(row=1, column=col)
        celda.font = Font(name=fuente_base, bold=True, color=COLOR_HEADER_TEXTO, size=11)
        celda.fill = PatternFill("solid", fgColor=COLOR_HEADER_FONDO)
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = borde_fino

    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(max_col)}{max_fila}"

    # --- Cuerpo: fuente, bordes, zebra striping ----------------------------
    for fila in range(2, max_fila + 1):
        relleno_zebra = PatternFill("solid", fgColor=COLOR_FILA_PAR) if fila % 2 == 0 else None
        for col in range(1, max_col + 1):
            celda = ws.cell(row=fila, column=col)
            celda.font = Font(name=fuente_base, size=10)
            celda.border = borde_fino
            celda.alignment = Alignment(horizontal="center", vertical="center")
            if relleno_zebra:
                celda.fill = relleno_zebra

    # --- Formatos numéricos y de fecha (por encabezado) --------------------
    encabezados = {ws.cell(row=1, column=c).value: c for c in range(1, max_col + 1)}

    columnas_moneda = ["Monto_x", "Monto_y", "monto", "Diferencia_Monto"]
    columnas_fecha = ["Fecha_x", "Fecha_Referencia", "fecha"]

    for nombre in columnas_moneda:
        col = encabezados.get(nombre)
        if col:
            for fila in range(2, max_fila + 1):
                ws.cell(row=fila, column=col).number_format = '$#,##0.00;[RED]-$#,##0.00'
                ws.cell(row=fila, column=col).alignment = Alignment(horizontal="right", vertical="center")

    for nombre in columnas_fecha:
        col = encabezados.get(nombre)
        if col:
            for fila in range(2, max_fila + 1):
                ws.cell(row=fila, column=col).number_format = 'DD/MM/YYYY'

    # --- Resaltar "Diferencia_Monto" > 0 (posible descuadre) ---------------
    col_dif = encabezados.get("Diferencia_Monto")
    if col_dif:
        letra = get_column_letter(col_dif)
        rango = f"{letra}2:{letra}{max_fila}"
        ws.conditional_formatting.add(
            rango,
            CellIsRule(
                operator="greaterThan",
                formula=["0"],
                fill=PatternFill("solid", fgColor=COLOR_NO),
                font=Font(name=fuente_base, size=10, color=COLOR_NO_TEXTO, bold=True),
            ),
        )

    # --- SI / NO en verde / rojo -------------------------------------------
    columnas_si_no = ["Presente_CSV", "Presente_SQLite", "Presente_JSON", "Marca_Coincide"]
    for nombre in columnas_si_no:
        col = encabezados.get(nombre)
        if not col:
            continue
        letra = get_column_letter(col)
        rango = f"{letra}2:{letra}{max_fila}"
        ws.conditional_formatting.add(
            rango,
            CellIsRule(
                operator="equal",
                formula=['"SI"'],
                fill=PatternFill("solid", fgColor=COLOR_SI),
                font=Font(name=fuente_base, size=10, color=COLOR_SI_TEXTO, bold=True),
            ),
        )
        ws.conditional_formatting.add(
            rango,
            CellIsRule(
                operator="equal",
                formula=['"NO"'],
                fill=PatternFill("solid", fgColor=COLOR_NO),
                font=Font(name=fuente_base, size=10, color=COLOR_NO_TEXTO, bold=True),
            ),
        )

    # --- Ancho de columnas autoajustado -------------------------------------
    for col in range(1, max_col + 1):
        letra = get_column_letter(col)
        max_len = 0
        for fila in range(1, max_fila + 1):
            valor = ws.cell(row=fila, column=col).value
            if valor is not None:
                max_len = max(max_len, len(str(valor)))
        ws.column_dimensions[letra].width = min(max(max_len + 3, 12), 32)

    wb.save(ruta_salida)


# ---------------------------------------------------------------------
# Flujo principal
# ---------------------------------------------------------------------
def archivo():

    df = normalizador()

    print("DataFrame recibido correctamente.")
    print(f"Filas: {len(df)}")
    print(f"Columnas: {len(df.columns)}")

    df["Presente_CSV"] = np.where(
        df["ID_Transaccion"].notna(),
        "SI",
        "NO"
    )

    df["Presente_SQLite"] = np.where(
        df["Referencia"].notna(),
        "SI",
        "NO"
    )

    df["Presente_JSON"] = np.where(
        df["transaccion_id"].notna(),
        "SI",
        "NO"
    )

    df["Marca_Coincide"] = np.where(
        (df["marca"] == df["Marca_y"]) |
        (df["Marca_x"] == df["Marca_y"]),
        "SI",
        "NO"
    )

    df["Diferencia_Monto"] = (
        df[["Monto_x", "Monto_y", "monto"]].max(axis=1) -
        df[["Monto_x", "Monto_y", "monto"]].min(axis=1)
    )

    df["Es_Fraude"] = np.where(
    df["Tipo_Fraude"].notna() & (df["Tipo_Fraude"] != ""),
    "SI",
    "NO"
    )

    columnas = [
        "ID_Transaccion",
        "Clasificacion",
        "Presente_CSV",
        "Presente_SQLite",
        "Presente_JSON",
        "Monto_x",
        "Monto_y",
        "monto",
        "Diferencia_Monto",
        "Fecha_x",
        "Fecha_Referencia",
        "fecha",
        "Estado_x",
        "Estado_y",
        "estado",
        "Banco_x",
        "Marca_x",
        "Marca_y",
        "marca",
        "Marca_Coincide",
        "Centro_Costo",
        "id",
        "Es_Fraude",
        "Tipo_Fraude",
        "Nivel_Riesgo",
        "Retencion_IVA_ICA",
        "Retencion_Fuente_IVA",
        "Retencion_IVA_ICA_Fuente",
        "Observaciones",
    ]

    df = df.reindex(columns=columnas)

    ruta_salida = (
        Path(__file__).resolve().parents[2]
        / "salida"
        / "resultado_conciliacion.xlsx"
    )

    df.to_excel(ruta_salida, index=False)
    estilizar_excel(ruta_salida)

    print(f"Excel guardado y estilizado correctamente en:\n{ruta_salida}")

    return df


if __name__ == "__main__":
    archivo()