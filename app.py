
import streamlit as st
import pandas as pd
import ifcopenshell
import ifcopenshell.util.element as element_util
import tempfile
import os
import io

# ==========================================
# OPENBIM 5D PERU
# Version 0.1.0
# ==========================================

st.set_page_config(
    page_title="OpenBIM 5D Perú",
    page_icon="🏗️",
    layout="wide"
)

# ESTILO VISUAL

st.markdown("""
<style>
.main-title {
    font-size: 32px;
    font-weight: 800;
    color: #2563eb;
}
.subtitle {
    font-size: 14px;
    color: #64748b;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">OPENBIM 5D PERÚ</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Engineering | BIM | Cost Management | Open Standards'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

# ==========================================
# MOTOR DE LECTURA IFC
# ==========================================

def extract_ifc_data(file_path):

    model = ifcopenshell.open(file_path)

    elements = []
    quantities = []
    properties = []

    for product in model.by_type("IfcElement"):

        guid = getattr(product, "GlobalId", None)

        if not guid:
            continue

        ifc_class = product.is_a()

        name = getattr(product, "Name", None) or "Sin nombre"

        container = element_util.get_container(product)

        level = (
            getattr(container, "Name", None)
            if container else "Sin nivel"
        )

        type_object = element_util.get_type(product)

        type_name = (
            getattr(type_object, "Name", None)
            if type_object else ""
        )

        elements.append({
            "GlobalId": guid,
            "Clase IFC": ifc_class,
            "Nombre": name,
            "Tipo": type_name or "",
            "Nivel": level
        })

        # PROPIEDADES IFC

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

        # CANTIDADES IFC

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
                        "Conjunto": qto_name,
                        "Cantidad": quantity_name,
                        "Valor": float(value)
                    })

    return (
        pd.DataFrame(elements),
        pd.DataFrame(quantities),
        pd.DataFrame(properties)
    )


# ==========================================
# ESTADO DE LA APLICACION
# ==========================================

for key in ["elements", "quantities", "properties"]:

    if key not in st.session_state:
        st.session_state[key] = None


# ==========================================
# MENU PRINCIPAL
# ==========================================

menu = st.sidebar.radio(
    "MÓDULOS DE INGENIERÍA",
    [
        "Dashboard",
        "Gestión de modelos IFC",
        "Extracción de metrados",
        "Presupuestos 5D",
        "Auditoría BIM",
        "Interoperabilidad"
    ]
)

st.sidebar.divider()
st.sidebar.caption("OPENBIM 5D PERÚ")
st.sidebar.caption("Versión 0.1.0")


# ==========================================
# DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.header("Panel de control")

    elements = st.session_state["elements"]
    quantities = st.session_state["quantities"]

    n_elements = len(elements) if elements is not None else 0
    n_quantities = len(quantities) if quantities is not None else 0

    c1, c2, c3 = st.columns(3)

    c1.metric("Elementos BIM", n_elements)
    c2.metric("Registros Qto", n_quantities)

    c3.metric(
        "Clases IFC",
        elements["Clase IFC"].nunique()
        if n_elements else 0
    )

    if elements is None:
        st.info("Cargue un modelo IFC para comenzar.")

    elif not elements.empty:

        st.subheader("Distribución de elementos")

        st.bar_chart(
            elements["Clase IFC"].value_counts()
        )


# ==========================================
# GESTION DE MODELOS IFC
# ==========================================

elif menu == "Gestión de modelos IFC":

    st.header("Gestión de modelos BIM")

    uploaded_file = st.file_uploader(
        "Seleccionar archivo IFC",
        type=["ifc"]
    )

    if uploaded_file:

        st.write("Archivo:", uploaded_file.name)

        if st.button("Procesar modelo IFC", type="primary"):

            temp_path = None

            try:

                with tempfile.NamedTemporaryFile(
                    suffix=".ifc",
                    delete=False
                ) as temp_file:

                    temp_file.write(uploaded_file.getvalue())
                    temp_path = temp_file.name

                with st.spinner("Leyendo modelo IFC..."):

                    elements, quantities, properties = (
                        extract_ifc_data(temp_path)
                    )

                    st.session_state["elements"] = elements
                    st.session_state["quantities"] = quantities
                    st.session_state["properties"] = properties

                    st.session_state["model_name"] = uploaded_file.name

                st.success("Modelo IFC procesado correctamente.")

            except Exception as error:

                st.error(f"Error de procesamiento: {error}")

            finally:

                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)

    elements = st.session_state["elements"]

    if elements is not None:

        st.subheader("Inventario del modelo")

        st.dataframe(
            elements,
            use_container_width=True
        )


# ==========================================
# EXTRACCION DE METRADOS
# ==========================================

elif menu == "Extracción de metrados":

    st.header("Motor de cantidades BIM")

    quantities = st.session_state["quantities"]

    if quantities is None or quantities.empty:

        st.warning(
            "No se encontraron cantidades Qto. "
            "Procese primero un modelo IFC."
        )

    else:

        st.dataframe(
            quantities,
            use_container_width=True
        )

        st.download_button(
            "Exportar cantidades CSV",
            quantities.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="metrados_ifc.csv",
            mime="text/csv"
        )


# ==========================================
# PRESUPUESTOS 5D
# ==========================================

elif menu == "Presupuestos 5D":

    st.header("Gestión de costos 5D")

    st.info(
        "Módulo preparado para vincular elementos IFC "
        "con partidas, unidades, metrados y precios unitarios."
    )

    if st.session_state["quantities"] is not None:

        st.write(
            "Cantidades disponibles:",
            len(st.session_state["quantities"])
        )


# ==========================================
# AUDITORIA BIM
# ==========================================

elif menu == "Auditoría BIM":

    st.header("Auditoría de información BIM")

    elements = st.session_state["elements"]

    if elements is None:

        st.warning("No existe un modelo IFC cargado.")

    else:

        st.metric(
            "Elementos identificados",
            len(elements)
        )

        st.metric(
            "Identificadores GlobalId únicos",
            elements["GlobalId"].nunique()
        )

        st.info(
            "Auditoría preliminar. Los controles ISO 19650 "
            "se implementarán mediante reglas verificables."
        )


# ==========================================
# INTEROPERABILIDAD
# ==========================================

elif menu == "Interoperabilidad":

    st.header("Centro de interoperabilidad")

    st.markdown("""
    ### Formatos y conectores previstos

    - IFC / IfcOpenShell
    - Revit
    - Navisworks
    - S10
    - Presto 5D
    - Excel / CSV
    - Model Context Protocol (MCP)
    """)

    st.info(
        "Los conectores específicos se desarrollarán "
        "y validarán en las siguientes versiones."
    )

st.sidebar.success("Sistema inicializado")
