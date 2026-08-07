from src.services.detectorFraude import reconciliar

def normalizador():

    df = reconciliar()

    df["marca"] = df["marca"].replace({
        "AMERICAN": "AMERICAN EAGLE",
        "NAF": "NAF NAF"
    })

    df["Marca_y"] = df["Marca_y"].replace({
        "AMERICAN": "AMERICAN EAGLE",
        "NAF": "NAF NAF"
    })

    return df