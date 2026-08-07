import pandas as pd 
from pathlib import Path

def leer_csv():
    ruta_csv = Path(__file__).resolve().parents[2] / "datos" / "autorizaciones.csv"

    df = pd.read_csv(ruta_csv, sep=";", engine="python")

    return df