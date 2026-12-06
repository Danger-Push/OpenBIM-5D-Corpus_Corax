
import ifcopenshell
import ifcopenshell.util.element as element_util
import pandas as pd


def extract_ifc_data(file_path):
    """
    Lee un modelo IFC y extrae:
    - Elementos constructivos.
    - Propiedades IFC.
    - Conjuntos de cantidades Qto.
    """

    model = ifcopenshell.open(file_path)

    elements = []
    quantities = []
    properties = []

    # Identificación de elementos constructivos
    for product in model.by_type("IfcElement"):

        guid = getattr(product, "GlobalId", None)

        if not guid:
            continue

        ifc_class = product.is_a()

        name = getattr(product, "Name", None) or "Sin nombre"

        description = (
            getattr(product, "Description", None) or ""
        )

        # Identificar nivel de ubicación
        container = element_util.get_container(product)

        level = (
            getattr(container, "Name", None)
            if container else "Sin nivel"
        )

        # Identificar tipo de elemento
        type_object = element_util.get_type(product)

        type_name = (
            getattr(type_object, "Name", None)
            if type_object else ""
        )

        elements.append({
            "GlobalId": guid,
            "Clase IFC": ifc_class,
            "Nombre": name,
            "Descripción": description,
            "Tipo": type_name,
            "Nivel": level
        })

        # Extraer propiedades
        psets = element_util.get_psets(
            product,
            psets_only=True
        )

        for pset_name, values in psets.items():

            for prop_name, value in values.items():

                if prop_name == "id":
                    continue

                if isinstance(value, (str, int, float, bool)):

                    properties.append({
                        "GlobalId": guid,
                        "Conjunto": pset_name,
                        "Propiedad": prop_name,
                        "Valor": value
                    })

        # Extraer conjuntos de cantidades
        qtos = element_util.get_psets(
            product,
            qtos_only=True
        )

        for qto_name, values in qtos.items():

            for quantity_name, value in values.items():

                if quantity_name == "id":
                    continue

                if isinstance(value, bool):
                    continue

                if isinstance(value, (int, float)):

                    quantities.append({
                        "GlobalId": guid,
                        "Clase IFC": ifc_class,
                        "Nombre": name,
                        "Nivel": level,
                        "Conjunto": qto_name,
                        "Cantidad": quantity_name,
                        "Valor": float(value)
                    })

    return {
        "elements": pd.DataFrame(elements),
        "quantities": pd.DataFrame(quantities),
        "properties": pd.DataFrame(properties)
    }
