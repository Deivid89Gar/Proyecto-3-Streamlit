# Titulo: app.py - Interfaz web de la red de transporte (Proyecto 3)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Frontend en Streamlit sobre grafo.py e io_handler.py.

"""Capa visual del proyecto. Ejecutar con:  streamlit run app.py

La logica vive en grafo.py (Grafo y Dijkstra) y en io_handler.py
(lectura y escritura de nodos.csv); aqui solo se arma la interfaz.
"""

import pandas as pd
import streamlit as st

from grafo import Dijkstra, Grafo
from io_handler import RUTA_CSV, guardar_conexion, leer_csv

# Alto maximo de los mapas del grafo (en pixeles). Si se ven muy grandes
# o muy chicos en tu pantalla, cambia este numero.
ALTO_MAPA = 360


# ----------------------------------------------------------
# Funciones de apoyo para dibujar
# ----------------------------------------------------------
def colores_grafo() -> dict:
    """Colores del dibujo segun el modo (claro u oscuro) activo."""
    if st.context.theme.type == "dark":
        return {"nodo": "#13222A", "borde": "#3B5560", "texto": "#E2E8F0",
                "linea": "#4B6470", "ruta": "#2DD4BF", "texto_ruta": "#0B1416"}
    return {"nodo": "#F3F6F8", "borde": "#94A3B8", "texto": "#1E293B",
            "linea": "#94A3B8", "ruta": "#0F766E", "texto_ruta": "#FFFFFF"}


def dibujar_grafo(conexiones: list, ruta: list) -> str:
    """Arma el dibujo del grafo en lenguaje DOT (Graphviz).

    Si se pasa una ruta, sus nodos y aristas se pintan de color.
    """
    color = colores_grafo()

    # pares de nodos que forman la ruta, ej: [A,C,B] -> {A-C, C-B}
    aristas_ruta = set()
    for i in range(len(ruta) - 1):
        aristas_ruta.add((ruta[i], ruta[i + 1]))
        aristas_ruta.add((ruta[i + 1], ruta[i]))

    lineas = [
        "graph {",
        'rankdir=LR; bgcolor="transparent"; pad=0.3; nodesep=0.5;',
        f'node [shape=circle, style=filled, fixedsize=true, width=0.55, '
        f'fontname="Inter", fontsize=13, penwidth=1.5, '
        f'fillcolor="{color["nodo"]}", color="{color["borde"]}", '
        f'fontcolor="{color["texto"]}"];',
        f'edge [color="{color["linea"]}", fontname="Inter", fontsize=11, '
        f'fontcolor="{color["texto"]}", penwidth=1.5];',
    ]

    # nodos de la ruta en color (inicio y fin con doble circulo)
    for i, nodo in enumerate(ruta):
        forma = "doublecircle" if i in (0, len(ruta) - 1) else "circle"
        lineas.append(
            f'"{nodo}" [shape={forma}, fillcolor="{color["ruta"]}", '
            f'color="{color["ruta"]}", fontcolor="{color["texto_ruta"]}"];'
        )

    # una linea por cada conexion (sin repetir A-B y B-A)
    dibujadas = set()
    for c in conexiones:
        par = tuple(sorted([c["Origen"], c["Destino"]]))
        if par in dibujadas:
            continue
        dibujadas.add(par)
        estilo = ""
        if (c["Origen"], c["Destino"]) in aristas_ruta:
            estilo = (f', color="{color["ruta"]}", fontcolor="{color["ruta"]}"'
                      f', penwidth=3.5')
        lineas.append(
            f'"{c["Origen"]}" -- "{c["Destino"]}" '
            f'[label=" {c["Peso"]:g} "{estilo}];'
        )

    lineas.append("}")
    return "\n".join(lineas)


# ----------------------------------------------------------
# Configuracion de la pagina
# ----------------------------------------------------------
st.set_page_config(page_title="Red de transporte",
                   page_icon=":material/route:", layout="wide")

st.title("Red de transporte", icon=":material/route:")
st.markdown(
    ":primary-badge[:material/school: Programacion III] "
    ":gray-badge[Proyecto 3] "
    ":blue-badge[:material/description: Archivos CSV] "
    ":violet-badge[:material/alt_route: Dijkstra]"
)
st.caption("Registra conexiones entre estaciones, guardalas en disco y "
           "encuentra la ruta mas corta.")

# ----------------------------------------------------------
# Inicializacion del grafo en session_state para persistencia en RAM
# Streamlit vuelve a correr todo el script en cada clic; con este if
# el CSV se lee solo la primera vez y el grafo se queda en memoria.
# ----------------------------------------------------------
if "grafo" not in st.session_state:
    # respaldo: si algo falla se trabaja con un grafo vacio
    st.session_state.grafo = Grafo()
    st.session_state.conexiones = []
    st.session_state.errores = []
    try:
        grafo_csv, conexiones_csv, errores_csv = leer_csv(RUTA_CSV)
        st.session_state.grafo = grafo_csv
        st.session_state.conexiones = conexiones_csv
        st.session_state.errores = errores_csv
    except FileNotFoundError:
        st.warning("Todavia no existe nodos.csv. Se creara al guardar la "
                   "primera conexion.", icon=":material/draft:")
    except PermissionError:
        st.error("No se pudo abrir nodos.csv. ¿Esta abierto en Excel?",
                 icon=":material/lock:")
    except UnicodeDecodeError:
        st.error("nodos.csv no esta guardado en UTF-8.",
                 icon=":material/error:")

# nombres cortos para usarlos en el resto del codigo
grafo = st.session_state.grafo
conexiones = st.session_state.conexiones
errores = st.session_state.errores

# ----------------------------------------------------------
# Barra lateral (sidebar): informacion y descarga del CSV
# ----------------------------------------------------------
with st.sidebar:
    st.header("Acerca del proyecto", icon=":material/info:")
    st.markdown(
        "Esta app guarda conexiones entre nodos en **nodos.csv** "
        "y calcula la ruta mas corta con el algoritmo de **Dijkstra**."
    )

    st.subheader("Archivo de datos", icon=":material/folder_open:")
    # boton para volver a leer el CSV (por si se edito a mano)
    if st.button("Recargar desde CSV", icon=":material/refresh:",
                 width="stretch"):
        del st.session_state.grafo   # al borrarlo, el if de arriba
        st.rerun()                   # vuelve a leer el archivo

    # boton para descargar el archivo CSV actual
    try:
        with open(RUTA_CSV, "r", encoding="utf-8-sig") as archivo:
            contenido = archivo.read()
        st.download_button("Descargar nodos.csv", data=contenido,
                           file_name="nodos.csv", mime="text/csv",
                           icon=":material/download:", width="stretch")
    except FileNotFoundError:
        st.caption("Todavia no existe nodos.csv")

    st.space("medium")
    st.caption(":material/person: David Garcia Magallon  \n"
               "Programacion III - Unidad 3 - Proyecto 3")

# ----------------------------------------------------------
# Resumen con numeros
# ----------------------------------------------------------
with st.container(horizontal=True):
    st.metric(":material/radio_button_checked: Nodos", len(grafo.nodos),
              border=True)
    st.metric(":material/timeline: Conexiones validas", len(conexiones),
              border=True)
    st.metric(":material/report: Filas con error", len(errores), border=True)

# ----------------------------------------------------------
# Pestanas: una por cada opcion del menu de main.py
# ----------------------------------------------------------
tab_agregar, tab_red, tab_ruta = st.tabs([
    ":material/add_circle: Agregar conexion",
    ":material/hub: Ver red",
    ":material/directions: Ruta mas corta",
])

# ---- 1. Agregar conexion ----
with tab_agregar:
    st.subheader("Nueva conexion", icon=":material/add_road:")
    st.caption("La conexion se guarda en nodos.csv y se agrega al grafo "
               "en memoria. Los nombres se convierten a mayusculas.")
    # st.form hace que todo se envie junto al presionar el boton
    with st.form("form_conexion", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        origen = c1.text_input("Nodo origen", placeholder="Ej: A",
                               icon=":material/trip_origin:")
        destino = c2.text_input("Nodo destino", placeholder="Ej: B",
                                icon=":material/location_on:")
        texto_peso = c3.text_input("Peso", placeholder="Ej: 4 o 2.5",
                                   icon=":material/scale:")
        enviado = st.form_submit_button("Guardar conexion",
                                        icon=":material/save:",
                                        type="primary")

    if enviado:
        origen = origen.strip().upper()
        destino = destino.strip().upper()
        try:
            # las mismas validaciones que pedir_nodo() y pedir_peso()
            if origen == "" or destino == "":
                raise ValueError("el nombre del nodo no puede estar vacio")
            peso = float(texto_peso)
            if peso < 0:
                raise ValueError("el peso no puede ser negativo")
        except ValueError as error:
            if "could not convert" in str(error):
                st.error(f"'{texto_peso}' no es un numero. Ej: 4 o 2.5",
                         icon=":material/error:")
            else:
                st.error(f"Error: {error}", icon=":material/error:")
        else:
            try:
                # 1) se guarda en el archivo (persistencia en disco)
                guardar_conexion(origen, destino, peso, RUTA_CSV)
            except PermissionError:
                st.error("No se pudo guardar: nodos.csv esta abierto en "
                         "otro programa (¿Excel?).", icon=":material/lock:")
            else:
                # 2) se agrega al grafo en memoria (persistencia en RAM)
                grafo.agregar_arista(origen, destino, peso)
                conexiones.append(
                    {"Origen": origen, "Destino": destino, "Peso": peso}
                )
                # st.toast muestra un aviso flotante que sigue tras recargar
                st.toast(f"Conexion {origen} - {destino} (peso {peso:g}) "
                         f"guardada en nodos.csv",
                         icon=":material/check_circle:")
                st.rerun()  # recargar la pagina para ver la conexion nueva

# ---- 2. Ver red ----
with tab_red:
    if len(conexiones) == 0:
        st.info("No hay conexiones. Agrega una en la primera pestana.",
                icon=":material/info:")
    else:
        col_grafo, col_tabla = st.columns([3, 2], gap="medium")
        with col_grafo:
            with st.container(border=True):
                st.subheader("Mapa de la red", icon=":material/hub:")
                st.graphviz_chart(dibujar_grafo(conexiones, []),
                                  width="stretch", height=ALTO_MAPA,
                                  alt="Grafo de la red de transporte")
        with col_tabla:
            with st.container(border=True):
                st.subheader("Conexiones", icon=":material/table_rows:")
                # la tabla se arma como DataFrame de pandas
                tabla_conexiones = pd.DataFrame(
                    conexiones, columns=["Origen", "Destino", "Peso"])
                st.dataframe(
                    tabla_conexiones, hide_index=True, width="stretch",
                    column_config={
                        "Peso": st.column_config.NumberColumn(
                            "Peso", format="%.1f"),
                    },
                    alt="Tabla de conexiones cargadas desde nodos.csv",
                )

    # filas que se omitieron por tener errores
    if len(errores) > 0:
        with st.expander(f"Filas omitidas del CSV ({len(errores)})",
                         icon=":material/warning:"):
            for mensaje in errores:
                st.warning(mensaje, icon=":material/warning:")

# ---- 3. Ruta mas corta (Dijkstra) ----
with tab_ruta:
    if len(grafo.nodos) == 0:
        st.info("No hay nodos cargados, agrega conexiones primero.",
                icon=":material/info:")
    else:
        nombres = sorted(grafo.nodos)
        # los nodos se escriben a mano con st.text_input
        with st.form("form_ruta"):
            c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
            texto_inicio = c1.text_input("Nodo de inicio",
                                         placeholder="Ej: A",
                                         icon=":material/trip_origin:")
            texto_fin = c2.text_input("Nodo de destino",
                                      placeholder="Ej: W",
                                      icon=":material/location_on:")
            calcular = c3.form_submit_button("Calcular ruta",
                                             icon=":material/play_arrow:",
                                             type="primary",
                                             width="stretch")
        st.caption("Nodos disponibles: " + ", ".join(nombres))

        ruta = []
        if calcular:
            inicio = texto_inicio.strip().upper()
            fin = texto_fin.strip().upper()
            try:
                if inicio == "" or fin == "":
                    raise ValueError("escribe el nodo de inicio y el de "
                                     "destino")
                # calcular() lanza KeyError si un nodo no existe
                ruta, peso_total = Dijkstra(grafo).calcular(inicio, fin)
            except ValueError as error:
                st.warning(f"Falta un dato: {error}.",
                           icon=":material/edit:")
                calcular = False
            except KeyError as error:
                st.error(f"El nodo {error} no existe en la red. Revisa la "
                         f"lista de nodos disponibles.",
                         icon=":material/wrong_location:")
                calcular = False

        if calcular:
            if len(ruta) == 0:
                st.error(f"No existe una ruta entre {inicio} y {fin}",
                         icon=":material/wrong_location:")
            else:
                # la ruta como "insignias" unidas por flechas
                st.markdown(" :material/arrow_forward: ".join(
                    f":primary-badge[{nodo}]" for nodo in ruta))

                with st.container(horizontal=True):
                    st.metric(":material/scale: Peso total",
                              f"{peso_total:g}", border=True)
                    st.metric(":material/pin_drop: Paradas", len(ruta),
                              border=True)
                    st.metric(":material/linear_scale: Tramos",
                              len(ruta) - 1, border=True)

                col_grafo, col_tramos = st.columns([3, 2], gap="medium")
                with col_grafo:
                    with st.container(border=True):
                        st.graphviz_chart(
                            dibujar_grafo(conexiones, ruta), width="stretch",
                            height=ALTO_MAPA,
                            alt=f"Ruta mas corta de {inicio} a {fin}")
                with col_tramos:
                    # detalle de cada tramo con su peso
                    tramos = []
                    for i in range(len(ruta) - 1):
                        a = ruta[i]
                        b = ruta[i + 1]
                        tramos.append({"Tramo": f"{a} → {b}",
                                       "Peso": grafo.nodos[a].vecinos[b]})
                    peso_max = max([t["Peso"] for t in tramos] + [1])
                    tabla_tramos = pd.DataFrame(tramos,
                                                columns=["Tramo", "Peso"])
                    st.dataframe(
                        tabla_tramos, hide_index=True, width="stretch",
                        column_config={
                            "Peso": st.column_config.ProgressColumn(
                                "Peso", format="%.1f", min_value=0,
                                max_value=peso_max),
                        },
                        alt="Detalle de los tramos de la ruta",
                    )
