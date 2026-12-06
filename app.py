
import streamlit as st
import pandas as pd
import ifcopenshell
import tempfile
import os
import io

from core.ifc_reader import extract_ifc_data
from core.quantity_engine import process_quantities
from core.cost_engine import calculate_budget


# ==========================================
# OPENBIM 5D PERU
# INTEGRATED ENGINEERING PLATFORM
# VERSION 0.2.0
# ==========================================

st.set_page_config(
    page_title="OpenBIM 5D Perú",
    page_icon="🏗️",
    layout="wide"
)

# ==========================================
# ESTILO
# ==========================================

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
    'BIM Engineering | Open Standards | Cost Management'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# ESTADO DE SESION
# ==========================================

defaults = {
    "elements": None,
    "quantities": None,
    "properties": None,
    "quantity_summary": None,
    "observations": None,
    "budget": None,
    "unassigned": None,
    "cost_summary": None,
    "cost_mapping": None,
    "model_name": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# NAVEGACION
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
st.sidebar.caption("Versión 0.2.0")


# ==========================================
# DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.header("Panel de ingeniería BIM 5D")

    elements = st.session_state["elements"]
    quantities = st.session_state["quantities"]
    budget = st.session_state["budget"]

    n_elements = len(elements) if elements is not None else 0
    n_quantities = len(quantities) if quantities is not None else 0

    total_cost = (
        budget["Parcial"].sum()
        if budget is not None and not budget.empty
        else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Elementos BIM", n_elements)
    c2.metric("Registros Qto", n_quantities)
    c3.metric("Costo directo", f"S/ {total_cost:,.2f}")

    if st.session_state["model_name"]:
        st.success(
            f"Modelo activo: {st.session_state['model_name']}"
        )
    else:
        st.info("Todavía no se ha cargado un modelo IFC.")

    if elements is not None and not elements.empty:

        st.subheader("Distribución de elementos IFC")

        st.bar_chart(
            elements["Clase IFC"].value_counts()
        )


# ==========================================
# GESTION IFC
# ==========================================

elif menu == "Gestión de modelos IFC":

    st.header("Gestión de modelos BIM")

    uploaded = st.file_uploader(
        "Cargar modelo IFC",
        type=["ifc"]
    )

    if uploaded:

        st.write("Archivo:", uploaded.name)

        if st.button(
            "Procesar modelo",
            type="primary"
        ):

            temp_path = None

            try:

                with tempfile.NamedTemporaryFile(
                    suffix=".ifc",
                    delete=False
                ) as temp:

                    temp.write(uploaded.getvalue())
                    temp_path = temp.name

                with st.spinner("Procesando modelo IFC..."):

                    data = extract_ifc_data(temp_path)

                    elements = data["elements"]
                    raw_quantities = data["quantities"]
                    properties = data["properties"]

                    processed = process_quantities(
                        raw_quantities
                    )

                    st.session_state["elements"] = elements

                    st.session_state["quantities"] = (
                        processed["quantities"]
                    )

                    st.session_state["quantity_summary"] = (
                        processed["summary"]
                    )

                    st.session_state["observations"] = (
                        processed["observations"]
                    )

                    st.session_state["properties"] = properties

                    st.session_state["model_name"] = uploaded.name

                    st.session_state["budget"] = None
                    st.session_state["unassigned"] = None
                    st.session_state["cost_summary"] = None
                    st.session_state["cost_mapping"] = None

                st.success("Modelo procesado correctamente.")

            except Exception as error:

                st.error(f"Error de procesamiento: {error}")

            finally:

                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)

    elements = st.session_state["elements"]

    if elements is not None:

        st.subheader("Inventario IFC")

        st.dataframe(
            elements,
            use_container_width=True
        )


# ==========================================
# METRADOS
# ==========================================

elif menu == "Extracción de metrados":

    st.header("Motor de extracción de cantidades")

    quantities = st.session_state["quantities"]
    summary = st.session_state["quantity_summary"]
    observations = st.session_state["observations"]

    if quantities is None:

        st.warning("Primero cargue un modelo IFC.")

    else:

        st.subheader("Cantidades validadas")

        st.dataframe(
            quantities,
            use_container_width=True
        )

        st.subheader("Consolidado de cantidades")

        st.dataframe(
            summary,
            use_container_width=True
        )

        st.subheader("Observaciones")

        if observations is not None and not observations.empty:

            st.warning(
                f"Se identificaron {len(observations)} "
                "registros que requieren revisión."
            )

            st.dataframe(
                observations,
                use_container_width=True
            )

        else:
            st.success("No hay observaciones en los controles básicos.")

        st.download_button(
            "Exportar metrados CSV",
            quantities.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="openbim_metrados.csv",
            mime="text/csv"
        )


# ==========================================
# PRESUPUESTOS 5D
# ==========================================

elif menu == "Presupuestos 5D":

    st.header("Motor de presupuestos 5D")

    quantities = st.session_state["quantities"]

    if quantities is None or quantities.empty:

        st.warning(
            "Primero procese un modelo IFC con cantidades Qto."
        )

    else:

        st.subheader("Correspondencia BIM - Presupuesto")

        # Crear plantilla de correspondencia
        if st.session_state["cost_mapping"] is None:

            keys = quantities[
                ["Clase IFC", "Cantidad", "Unidad"]
            ].drop_duplicates()

            mapping = keys.copy()

            mapping["Código partida"] = ""
            mapping["Descripción partida"] = ""
            mapping["Precio unitario"] = 0.0

            st.session_state["cost_mapping"] = mapping

        mapping = st.data_editor(
            st.session_state["cost_mapping"],
            num_rows="dynamic",
            use_container_width=True,
            key="cost_editor"
        )

        if st.button(
            "Calcular presupuesto",
            type="primary"
        ):

            try:

                result = calculate_budget(
                    quantities,
                    mapping
                )

                st.session_state["budget"] = result["detail"]

                st.session_state["unassigned"] = result["unassigned"]

                st.session_state["cost_summary"] = result["summary"]

                st.success("Presupuesto calculado.")

            except Exception as error:

                st.error(f"Error de cálculo: {error}")

        budget = st.session_state["budget"]

        if budget is not None:

            st.subheader("Detalle presupuestal")

            st.dataframe(
                budget,
                use_container_width=True
            )

            st.subheader("Resumen por partidas")

            st.dataframe(
                st.session_state["cost_summary"],
                use_container_width=True
            )

            total = budget["Parcial"].sum()

            st.metric(
                "Costo directo calculado",
                f"S/ {total:,.2f}"
            )

            unassigned = st.session_state["unassigned"]

            if unassigned is not None and not unassigned.empty:

                st.warning(
                    f"Elementos sin partida: {len(unassigned)}"
                )

                st.dataframe(
                    unassigned,
                    use_container_width=True
                )

            # Exportación Excel
            output = io.BytesIO()

            with pd.ExcelWriter(
                output,
                engine="openpyxl"
            ) as writer:

                budget.to_excel(
                    writer,
                    sheet_name="Detalle",
                    index=False
                )

                st.session_state["cost_summary"].to_excel(
                    writer,
                    sheet_name="Resumen",
                    index=False
                )

                mapping.to_excel(
                    writer,
                    sheet_name="Correspondencia",
                    index=False
                )

                if unassigned is not None:
                    unassigned.to_excel(
                        writer,
                        sheet_name="Sin asignar",
                        index=False
                    )

            st.download_button(
                "Exportar presupuesto Excel",
                output.getvalue(),
                file_name="presupuesto_openbim_5d.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )


# ==========================================
# AUDITORIA BIM
# ==========================================

elif menu == "Auditoría BIM":

    st.header("Auditoría de información BIM")

    elements = st.session_state["elements"]
    properties = st.session_state["properties"]

    if elements is None:

        st.warning("No existe un modelo cargado.")

    else:

        st.metric(
            "Elementos identificados",
            len(elements)
        )

        st.metric(
            "GlobalId únicos",
            elements["GlobalId"].nunique()
        )

        st.metric(
            "Registros de propiedades",
            len(properties)
        )

        st.info(
            "Controles preliminares. "
            "La verificación normativa ISO 19650 "
            "se desarrollará mediante reglas específicas."
        )

        st.subheader("Propiedades del modelo")

        st.dataframe(
            properties,
            use_container_width=True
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
    - BCF
    - Model Context Protocol (MCP)
    """)

    st.info(
        "Los conectores específicos se implementarán "
        "en las siguientes versiones."
    )

st.sidebar.success("Sistema inicializado")
