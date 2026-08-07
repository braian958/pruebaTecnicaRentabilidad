import unittest
import pandas as pd

from src.services.clasificacion import clasificar_transacciones


def construir_df(filas):
 
    columnas = [
        "ID_Transaccion", "Monto_x", "Estado_x",
        "monto", "transaccion_id", "estado",
        "Monto_y", "Referencia", "Estado_y",
    ]
    df = pd.DataFrame(filas)
    for col in columnas:
        if col not in df.columns:
            df[col] = float("nan")
    return df


class TestClasificarTransacciones(unittest.TestCase):

    def test_reconciliado_cuando_montos_y_estado_coinciden(self):
        df = construir_df([{
            "ID_Transaccion": "T1", "Monto_x": 1000,
            "monto": 1000, "transaccion_id": "T1",
            "Monto_y": 1000, "Referencia": "T1", "Estado_y": "CONTABILIZADO",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "RECONCILIADO")
        self.assertEqual(resultado.loc[0, "Observaciones"], "")

    def test_discrepancia_monto_cuando_los_montos_difieren(self):
        df = construir_df([{
            "ID_Transaccion": "T2", "Monto_x": 1000.0,
            "monto": 1000.0, "transaccion_id": "T2",
            "Monto_y": 900.0, "Referencia": "T2", "Estado_y": "CONTABILIZADO",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "DISCREPANCIA_MONTO")
        self.assertEqual(resultado.loc[0, "Observaciones"], "Diferencia de monto: 100.0")

    def test_discrepancia_estado_cuando_estado_sql_es_pendiente(self):

        df = construir_df([{
            "ID_Transaccion": "T3", "Monto_x": 1000.0, "Estado_x": "APROBADO",
            "monto": 1000.0, "transaccion_id": "T3", "estado": "APROBADO",
            "Monto_y": 1000.0, "Referencia": "T3", "Estado_y": "PENDIENTE",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "DISCREPANCIA_ESTADO")
        self.assertEqual(
            resultado.loc[0, "Observaciones"], "Estado CSV: APROBADO, JSON: APROBADO"
        )

    def test_discrepancia_estado_con_diferencia_de_monto_sobrescribe_observaciones(self):

        df = construir_df([{
            "ID_Transaccion": "T3b", "Monto_x": 1000.0, "Estado_x": "APROBADO",
            "monto": 1000.0, "transaccion_id": "T3b", "estado": "APROBADO",
            "Monto_y": 900.0, "Referencia": "T3b", "Estado_y": "PENDIENTE",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "DISCREPANCIA_ESTADO")
        self.assertEqual(
            resultado.loc[0, "Observaciones"], "Diferencia de monto: 100.0"
        )

    def test_no_encontrado_en_json_cuando_falta_transaccion_id(self):
        df = construir_df([{
            "ID_Transaccion": "T4", "Monto_x": 1000,
            "Monto_y": 1000, "Referencia": "T4", "Estado_y": "CONTABILIZADO",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "NO_ENCONTRADO_EN_JSON")

    def test_no_autorizado_cuando_falta_en_csv_y_en_sql(self):
        df = construir_df([{
            "transaccion_id": "T5", "monto": 1000, "estado": "COMPLETADO",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "NO_AUTORIZADO")

    def test_no_contabilizado_cuando_falta_referencia_sql(self):
        df = construir_df([{
            "ID_Transaccion": "T6", "Monto_x": 1000,
            "monto": 1000, "transaccion_id": "T6",
        }])
        resultado = clasificar_transacciones(df)
        self.assertEqual(resultado.loc[0, "Clasificacion"], "NO_CONTABILIZADO")


if __name__ == "__main__":
    unittest.main()
