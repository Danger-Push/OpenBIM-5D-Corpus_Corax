
import pandas as pd


# ==========================================
# OPENBIM 5D PERU
# QUANTITY ENGINE
# ==========================================

UNIT_MAP = {
    "length": "m",
    "area": "m2",
    "volume": "m3",
    "count": "und",
    "weight": "kg"
}


def classify_quantity(quantity_name):
    """
    Clasifica cantidades IFC por su denominación.
    La clasificación es preliminar y debe validarse
    contra el tipo de entidad IFC y su unidad.
    """

    name = str(quantity_name).lower()

    if "volume" in name:
        return "m3"

    if "area" in name:
        return "m2"

    if "length" in name:
        return "m"

    if "count" in name or "number" in name:
        return "und"

    if "weight" in name:
        return "kg"

    return "sin_clasificar"


def validate_quantities(quantities):
    """
    Valida registros de cantidades IFC.
    No modifica los valores originales.
    """

    if quantities is None or quantities.empty:
        return pd.DataFrame(), pd.DataFrame()

    required = [
        "GlobalId",
        "Clase IFC",
        "Conjunto",
        "Cantidad",
        "Valor"
    ]

    missing = [
        col for col in required
        if col not in quantities.columns
    ]

    if missing:
        raise ValueError(
            f"Faltan columnas requeridas: {missing}"
        )

    data = quantities.copy()

    data["Unidad inferida"] = data["Cantidad"].apply(
        classify_quantity
    )

    data["Estado"] = "Válido"

    data.loc[
        data["Valor"].isna(),
        "Estado"
    ] = "Valor nulo"

    data.loc[
        data["Valor"] < 0,
        "Estado"
    ] = "Valor negativo"

    data.loc[
        data["Unidad inferida"] == "sin_clasificar",
        "Estado"
    ] = "Unidad pendiente de identificar"

    valid = data[
        data["Estado"] == "Válido"
    ].copy()

    observations = data[
        data["Estado"] != "Válido"
    ].copy()

    return valid, observations


def remove_duplicate_records(quantities):
    """
    Elimina registros exactamente duplicados
    por elemento, conjunto y tipo de cantidad.
    """

    if quantities.empty:
        return quantities.copy()

    return quantities.drop_duplicates(
        subset=[
            "GlobalId",
            "Conjunto",
            "Cantidad"
        ],
        keep="first"
    ).copy()


def consolidate_quantities(quantities):
    """
    Consolida cantidades sin mezclar magnitudes
    distintas ni cantidades brutas y netas.
    """

    if quantities is None or quantities.empty:
        return pd.DataFrame()

    data = quantities.copy()

    data["Unidad"] = data["Cantidad"].apply(
        classify_quantity
    )

    data = remove_duplicate_records(data)

    summary = (
        data.groupby(
            [
                "Clase IFC",
                "Conjunto",
                "Cantidad",
                "Unidad"
            ],
            dropna=False
        )
        .agg(
            Elementos=("GlobalId", "nunique"),
            Cantidad_total=("Valor", "sum")
        )
        .reset_index()
    )

    return summary


def process_quantities(quantities):
    """
    Función principal del motor de metrados.
    """

    valid, observations = validate_quantities(
        quantities
    )

    valid = remove_duplicate_records(valid)

    summary = consolidate_quantities(valid)

    return {
        "quantities": valid,
        "summary": summary,
        "observations": observations
    }
