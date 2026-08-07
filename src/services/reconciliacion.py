import pandas as pd
from src.loaders.json_lectura import leer_json
from src.loaders.sql_lectura import leer_sql
from src.parsers.ExtractorMaracaYmonto import extraer_datos_csv

df_csv = extraer_datos_csv()
df_json = leer_json()
df_sql = leer_sql()

df_json["fecha"] = pd.to_datetime(df_json["fecha"])

df_sql["Fecha"] = pd.to_datetime(df_sql["Fecha"], format="%d/%m/%Y %H:%M")

df_csv["Fecha"] = pd.to_datetime(df_csv["Fecha"]) 

resultado = df_csv.merge(
    df_json,
    left_on="ID_Transaccion",
    right_on="transaccion_id",
    how="outer"
)

resultado = resultado.merge(
    df_sql,
    left_on="ID_Transaccion",
    right_on="Referencia",
    how="outer"
)

print(resultado.columns.tolist())



