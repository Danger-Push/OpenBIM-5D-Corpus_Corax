
import pandas as pd


def calculate_budget(quantities, mapping):
    """
    Motor preliminar de presupuestos BIM 5D.

    quantities:
        DataFrame con cantidades IFC.

    mapping:
        DataFrame con correspondencias presupuestales.

    La asociación se realiza por clase IFC,
    nombre de cantidad y unidad.
    """

    required_quantities = [
        "GlobalId",
        "Clase IFC",
        "Cantidad",
        "Valor"
    ]

    required_mapping = [
        "Clase IFC",
        "Cantidad",
        "Unidad",
        "Código partida",
        "Descripción partida",
        "Precio unitario"
    ]

    for column in required_quantities:
        if column not in quantities.columns:
            raise ValueError(
                f"Falta columna IFC: {column}"
            )

    for column in required_mapping:
        if column not in mapping.columns:
            raise ValueError(
                f"Falta columna presupuestal: {column}"
            )

    q = quantities.copy()
    m = mapping.copy()

    q["Valor"] = pd.to_numeric(
        q["Valor"], errors="raise"
    )

    m["Precio unitario"] = pd.to_numeric(
        m["Precio unitario"], errors="raise"
    )

    if (q["Valor"] < 0).any():
        raise ValueError(
            "Existen cantidades negativas que requieren revisión."
        )

    if (m["Precio unitario"] < 0).any():
        raise ValueError(
            "Existen precios unitarios negativos."
        )

    # Asociación de cantidades con partidas
    result = q.merge(
        m,
        on=["Clase IFC", "Cantidad"],
        how="inner",
        validate="many_to_many"
    )

    # Verificación de unidades
    if "Unidad" not in result.columns:
        raise ValueError("No se especificó unidad.")

    # Cálculo económico
    result["Metrado"] = result["Valor"]

    result["Parcial"] = (
        result["Metrado"] *
        result["Precio unitario"]
    )

    # Consolidación por partida
    summary = (
        result.groupby(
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
            Parcial=("Parcial", "sum")
        )
        .reset_index()
    )

    total = float(result["Parcial"].sum())

    return {
        "detail": result,
        "summary": summary,
        "direct_cost": total
    }
