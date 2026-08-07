import unittest
import pandas as pd

from src.services.detectorFraude import (
    construir_tipo_fraude,
    calcular_nivel_riesgo,
    detectar_fraude_patron,
)

def serie_booleana(valores):
    return pd.Series(valores)


class TestConstruirTipoFraude(unittest.TestCase):

    def test_sin_fraude_devuelve_nulo(self):
        resultado = construir_tipo_fraude(
            serie_booleana([False]), serie_booleana([False]),
            serie_booleana([False]), serie_booleana([False]),
        )
        self.assertTrue(pd.isna(resultado.iloc[0]))

    def test_una_sola_bandera_activa(self):
        resultado = construir_tipo_fraude(
            serie_booleana([False]), serie_booleana([True]),
            serie_booleana([False]), serie_booleana([False]),
        )
        self.assertEqual(resultado.iloc[0], "FRAUDE_MONTO")

    def test_varias_banderas_se_concatenan_en_orden(self):
        resultado = construir_tipo_fraude(
            serie_booleana([True]), serie_booleana([True]),
            serie_booleana([True]), serie_booleana([True]),
        )
        self.assertEqual(
            resultado.iloc[0],
            "FRAUDE_NO_AUTORIZADO;FRAUDE_MONTO;FRAUDE_HORA;FRAUDE_PATRON",
        )

    def test_procesa_multiples_filas_de_forma_independiente(self):
        resultado = construir_tipo_fraude(
            serie_booleana([False, True]),
            serie_booleana([False, False]),
            serie_booleana([False, False]),
            serie_booleana([False, False]),
        )
        self.assertTrue(pd.isna(resultado.iloc[0]))
        self.assertEqual(resultado.iloc[1], "FRAUDE_NO_AUTORIZADO")


class TestCalcularNivelRiesgo(unittest.TestCase):

    def test_no_autorizado_es_critico_aunque_haya_otras_banderas(self):
        resultado = calcular_nivel_riesgo(
            serie_booleana([True]), serie_booleana([True]),
            serie_booleana([True]), serie_booleana([True]),
        )
        self.assertEqual(resultado.iloc[0], "CRÍTICO")

    def test_monto_es_alto_si_no_autorizado_es_falso(self):
        resultado = calcular_nivel_riesgo(
            serie_booleana([False]), serie_booleana([True]),
            serie_booleana([True]), serie_booleana([False]),
        )
        self.assertEqual(resultado.iloc[0], "ALTO")

    def test_hora_o_patron_son_medio(self):
        solo_hora = calcular_nivel_riesgo(
            serie_booleana([False]), serie_booleana([False]),
            serie_booleana([True]), serie_booleana([False]),
        )
        solo_patron = calcular_nivel_riesgo(
            serie_booleana([False]), serie_booleana([False]),
            serie_booleana([False]), serie_booleana([True]),
        )
        self.assertEqual(solo_hora.iloc[0], "MEDIO")
        self.assertEqual(solo_patron.iloc[0], "MEDIO")

    def test_sin_ninguna_bandera_es_cadena_vacia(self):
        resultado = calcular_nivel_riesgo(
            serie_booleana([False]), serie_booleana([False]),
            serie_booleana([False]), serie_booleana([False]),
        )
        self.assertEqual(resultado.iloc[0], "")


class TestDetectarFraudePatron(unittest.TestCase):

    def _df_base(self, filas):
        return pd.DataFrame(filas)

    def test_dos_transacciones_mismo_banco_y_monto_dentro_de_la_ventana(self):
        df = self._df_base([
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:00:00")},
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:30:00")},
        ])
        resultado = detectar_fraude_patron(df, ventana_minutos=60)
        self.assertTrue(resultado.iloc[0])
        self.assertTrue(resultado.iloc[1])

    def test_dos_transacciones_fuera_de_la_ventana_no_marcan_patron(self):
        df = self._df_base([
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:00:00")},
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 12:00:00")},
        ])
        resultado = detectar_fraude_patron(df, ventana_minutos=60)
        self.assertFalse(resultado.iloc[0])
        self.assertFalse(resultado.iloc[1])

    def test_bancos_distintos_no_marcan_patron_aunque_el_monto_coincida(self):
        df = self._df_base([
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:00:00")},
            {"Banco_Referencia": "BANCO_B", "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:05:00")},
        ])
        resultado = detectar_fraude_patron(df, ventana_minutos=60)
        self.assertFalse(resultado.iloc[0])
        self.assertFalse(resultado.iloc[1])

    def test_filas_con_datos_faltantes_se_ignoran(self):
        df = self._df_base([
            {"Banco_Referencia": None, "Monto_Referencia": 1000.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:00:00")},
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": None,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 10:05:00")},
        ])
        resultado = detectar_fraude_patron(df, ventana_minutos=60)
        self.assertFalse(resultado.iloc[0])
        self.assertFalse(resultado.iloc[1])

    def test_solo_las_filas_cercanas_se_marcan_en_grupo_de_tres(self):
        df = self._df_base([
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 500.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 09:00:00")},
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 500.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 09:20:00")},
            {"Banco_Referencia": "BANCO_A", "Monto_Referencia": 500.0,
             "Fecha_Referencia": pd.Timestamp("2026-01-01 13:00:00")},
        ])
        resultado = detectar_fraude_patron(df, ventana_minutos=60)
        self.assertTrue(resultado.iloc[0])
        self.assertTrue(resultado.iloc[1])
        self.assertFalse(resultado.iloc[2])


if __name__ == "__main__":
    unittest.main()
