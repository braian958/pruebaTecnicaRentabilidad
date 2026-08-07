import json
import pandas as pd
from pathlib import Path

def leer_json():

    ruta_db = Path(__file__).resolve().parents[2] / "datos" / "movimientos_bancarios.json"

    with open(ruta_db, encoding="utf-8") as f:
        datos = json.load(f)

        df_json = pd.DataFrame(datos)

    print(df_json)

    return(df_json)