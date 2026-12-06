
import pandas as pd


# ==========================================
# OPENBIM 5D PERU
# QUANTITY ENGINE v0.2
# ==========================================

def classify_quantity(quantity_name):
    """Clasificación preliminar según nombre IFC."""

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


def remove_duplicate_records(data):
    """Elimina registros idénticos por elemento y Qto."""

    if data.empty:
        return data.copy()

    return data.drop_duplicates(
        subset=[
            "GlobalId",
            "Conjunto",
            "Cantidad"
        ],
        keep="first"
    ).copy()


def validate_quantities(quantities):

    required = [
        "GlobalId",
        "Clase IFC",
        "Conjunto",
        "Cantidad",
        "Valor"
    ]

    if quantities is None or quantities.empty:
        return pd.DataFrame(), pd.DataFrame()

    missing = [
        col for col in required
        if col not in quantities.columns
    ]

    if missing:
        raise ValueError(
            f"Columnas faltantes: {missing}"
        )

    data = quantities.copy()

    data["Valor"] = pd.to_numeric(
        data["Valor"],
        errors="coerce"
    )

    data["Unidad"] = data["Cantidad"].apply(
        classify_quantity
    )

    data["Estado"] = "Válido"

    data.loc[
        data["Valor"].isna(),
        "Estado"
    ] = "Valor no numérico"

    data.loc[
        data["Valor"] < 0,
        "Estado"
    ] = "Valor negativo"

    data.loc[
        data["Unidad"] == "sin_clasificar",
        "Estado"
    ] = "Unidad por verificar"

    valid = data[
        data["Estado"] == "Válido"
    ].copy()

    observations = data[
        data["Estado"] != "Válido"
    ].copy()

    return valid, observations


def consolidate_quantities(quantities):

    if quantities is None or quantities.empty:
        return pd.DataFrame()

    data = remove_duplicate_records(
        quantities
    )

    return (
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


def process_quantities(quantities):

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
