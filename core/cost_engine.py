
import pandas as pd


# ==========================================
# OPENBIM 5D PERU
# COST ENGINE v0.2
# ==========================================

def calculate_budget(quantities, mapping):

    required_q = [
        "GlobalId",
        "Clase IFC",
        "Conjunto",
        "Cantidad",
        "Valor",
        "Unidad"
    ]

    required_m = [
        "Clase IFC",
        "Cantidad",
        "Unidad",
        "Código partida",
        "Descripción partida",
        "Precio unitario"
    ]

    if quantities is None or quantities.empty:
        raise ValueError("No existen cantidades IFC.")

    for col in required_q:
        if col not in quantities.columns:
            raise ValueError(f"Falta columna IFC: {col}")

    for col in required_m:
        if col not in mapping.columns:
            raise ValueError(f"Falta columna de presupuesto: {col}")

   
q = quantities.copy()
m = mapping.copy()

m = m[
    m["Código partida"].fillna("").astype(str).str.strip().ne("") &
    m["Descripción partida"].fillna("").astype(str).str.strip().ne("")
].copy()

    q["Valor"] = pd.to_numeric(
        q["Valor"], errors="coerce"
    )

    m["Precio unitario"] = pd.to_numeric(
        m["Precio unitario"], errors="coerce"
    )

    if q["Valor"].isna().any():
        raise ValueError("Hay cantidades no numéricas.")

    if m["Precio unitario"].isna().any():
        raise ValueError("Hay precios no numéricos.")

    if (q["Valor"] < 0).any():
        raise ValueError("Existen cantidades negativas.")

    if (m["Precio unitario"] < 0).any():
        raise ValueError("Existen precios negativos.")

    if m.duplicated(
        subset=["Clase IFC", "Cantidad", "Unidad"]
    ).any():
        raise ValueError(
            "Hay reglas presupuestales duplicadas "
            "para una misma clase, cantidad y unidad."
        )

    # Asociación dimensional estricta
    result = q.merge(
        m,
        on=["Clase IFC", "Cantidad", "Unidad"],
        how="left",
        validate="many_to_one",
        indicator=True
    )

    result["Estado de asignación"] = (
        result["_merge"].map({
            "both": "Asignado",
            "left_only": "Sin partida"
        })
    )

    assigned = result[
        result["_merge"] == "both"
    ].copy()

    assigned["Metrado"] = assigned["Valor"]

    assigned["Parcial"] = (
        assigned["Metrado"] *
        assigned["Precio unitario"]
    )

    summary = (
        assigned.groupby(
            [
                "Código partida",
                "Descripción partida",
                "Unidad",
                "Precio unitario"
            ],
            dropna=False
        )
        .agg(
            Metrado=("Metrado", "sum"),
            Parcial=("Parcial", "sum"),
            Elementos=("GlobalId", "nunique")
        )
        .reset_index()
    )

    return {
        "detail": assigned,
        "unassigned": result[
            result["_merge"] == "left_only"
        ].copy(),
        "summary": summary,
        "direct_cost": float(
            assigned["Parcial"].sum()
        )
    }
