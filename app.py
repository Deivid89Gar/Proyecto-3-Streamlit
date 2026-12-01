# Titulo: app.py - Interfaz web de la red de transporte (Proyecto 4)
# Autor: David Garcia Magallon
# Fecha: 30 de noviembre de 2026
# Descripcion: Frontend en Streamlit. La interfaz no se conecta
#              directamente a la base de datos; usa las funciones de
#              db_handler.py.

"""Capa visual del proyecto. Ejecutar con:  streamlit run app.py

- grafos.py: validaciones, Grafo y Dijkstra.
- db_handler.py: base de datos nodos.db (esquema, JOIN y CRUD).
- app.py (este archivo): solo arma la interfaz.

La base se consulta una vez y el grafo queda en st.session_state; solo
se vuelve a consultar despues de guardar, editar o eliminar algo.
"""

import streamlit as st

from db_handler import (RUTA_DB, ConexionDuplicadaError, ErrorBaseDatos,
                        actualizar_peso, cargar_red, eliminar_conexion,
                        exportar_csv, inicializar_bd, insertar_conexion)
from grafos import Dijkstra, Grafo

# Alto maximo de los mapas del grafo (en pixeles).
ALTO_MAPA = 360


# ----------------------------------------------------------
# Funciones de apoyo para dibujar
# ----------------------------------------------------------
def colores_grafo() -> dict[str, str]:
    """Colores del dibujo segun el modo (claro u oscuro) activo."""
    if st.context.theme.type == "dark":
        return {"nodo": "#13222A", "borde": "#3B5560", "texto": "#E2E8F0",
                "linea": "#4B6470", "ruta": "#2DD4BF", "texto_ruta": "#0B1416"}
    return {"nodo": "#F3F6F8", "borde": "#94A3B8", "texto": "#1E293B",
            "linea": "#94A3B8", "ruta": "#0F766E", "texto_ruta": "#FFFFFF"}


def dibujar_grafo(aristas: list[tuple[str, str, float]],
                  ruta: list[str]) -> str:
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

    # una linea por cada conexion; las de la ruta van resaltadas
    for origen, destino, peso in aristas:
        estilo = ""
        if (origen, destino) in aristas_ruta:
            estilo = (f', color="{color["ruta"]}", fontcolor="{color["ruta"]}"'
                      f', penwidth=3.5')
        lineas.append(f'"{origen}" -- "{destino}" '
                      f'[label=" {peso:g} "{estilo}];')

    lineas.append("}")
    return "\n".join(lineas)


# ----------------------------------------------------------
# Estado de la sesion (memoria RAM)
# ----------------------------------------------------------
def sincronizar_memoria() -> bool:
    """Vuelve a leer nodos.db (JOIN) y actualiza st.session_state.

    Se llama al abrir la app y despues de cada cambio en la base.
    Regresa True si la lectura salio bien.
    """
    try:
        grafo, registros = cargar_red()
    except ErrorBaseDatos as error:
        st.error(f"No se pudo leer nodos.db: {error}. Si esta abierta en "
                 "DBeaver, guarda o descarta los cambios pendientes.",
                 icon=":material/database:")
        return False
    except ValueError as error:
        st.warning(f"Hay un dato invalido en nodos.db ({error}). "
                   "Corrigelo desde DBeaver.", icon=":material/warning:")
        return False

    st.session_state.grafo = grafo
    st.session_state.conexiones = registros
    return True


def cargar_en_sesion() -> None:
    """Prepara la base y el grafo una sola vez por sesion.

    Streamlit vuelve a correr todo el script en cada clic; con este if
    la base se consulta solo la primera vez.
    """
    if "grafo" in st.session_state:
        return

    # respaldo: si algo falla se trabaja con un grafo vacio
    st.session_state.grafo = Grafo()
    st.session_state.conexiones = []
    st.session_state.avisos = []
    try:
        st.session_state.avisos = inicializar_bd()
    except ErrorBaseDatos as error:
        st.error(f"No se pudo preparar nodos.db: {error}",
                 icon=":material/database:")
        return
    except OSError as error:
        st.error(f"No se pudo abrir un archivo: {error}",
                 icon=":material/lock:")
        return
    sincronizar_memoria()


# ----------------------------------------------------------
# Partes fijas de la pagina
# ----------------------------------------------------------
def mostrar_encabezado() -> None:
    """Titulo, etiquetas y descripcion de la app."""
    st.title("Red de transporte", icon=":material/route:")
    st.markdown(
        ":primary-badge[:material/school: Programacion III] "
        ":gray-badge[Proyecto 4] "
        ":blue-badge[:material/database: SQLite] "
        ":violet-badge[:material/alt_route: Dijkstra]"
    )
    st.caption("Registra conexiones entre estaciones, guardalas en una base "
               "de datos SQLite y encuentra la ruta mas corta.")


def mostrar_barra_lateral() -> None:
    """Barra lateral: informacion, recarga y descarga de datos."""
    with st.sidebar:
        st.header("Acerca del proyecto", icon=":material/info:")
        st.markdown(
            "Las conexiones se guardan en **nodos.db** (tablas `nodos` y "
            "`conexiones`) y la ruta se calcula con **Dijkstra**."
        )

        st.subheader("Base de datos", icon=":material/database:")
        st.caption("Ruta del archivo (para abrirlo en DBeaver):")
        st.code(RUTA_DB, language=None, wrap_lines=True)
        # por si se edito la base desde DBeaver
        if st.button("Recargar desde nodos.db", icon=":material/refresh:",
                     width="stretch"):
            if sincronizar_memoria():
                st.toast("Datos recargados desde nodos.db",
                         icon=":material/check_circle:")

        st.download_button(
            "Descargar conexiones (CSV)",
            data=exportar_csv(st.session_state.conexiones),
            file_name="conexiones.csv", mime="text/csv",
            icon=":material/download:", width="stretch")

        st.space("medium")
        st.caption(":material/person: David Garcia Magallon  \n"
                   "Programacion III - Unidad 4 - Proyecto 4")


def mostrar_resumen(grafo: Grafo) -> None:
    """Tarjetas con el numero de nodos y conexiones."""
    with st.container(horizontal=True):
        st.metric(":material/radio_button_checked: Nodos",
                  len(grafo.nodos), border=True)
        st.metric(":material/timeline: Conexiones",
                  len(grafo.aristas()), border=True)


# ----------------------------------------------------------
# Pestana 1: registrar conexion (Create)
# ----------------------------------------------------------
def mostrar_agregar(grafo: Grafo) -> None:
    """Formulario para registrar una conexion nueva."""
    st.subheader("Nueva conexion", icon=":material/add_road:")
    st.caption("Elige un nodo de la lista o escribe uno nuevo. Los nombres "
               "solo llevan letras y numeros y se guardan en mayusculas.")
    nodos = sorted(grafo.nodos)
    with st.form("form_conexion", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        origen = c1.selectbox("Nodo origen", nodos, index=None,
                              accept_new_options=True,
                              placeholder="Elige o escribe")
        destino = c2.selectbox("Nodo destino", nodos, index=None,
                               accept_new_options=True,
                               placeholder="Elige o escribe")
        # min_value impide pesos de cero o negativos desde la interfaz
        peso = c3.number_input("Peso", min_value=0.1, value=1.0, step=0.5,
                               format="%.1f")
        enviado = st.form_submit_button("Guardar conexion",
                                        icon=":material/save:",
                                        type="primary")
    if not enviado:
        return

    try:
        # db_handler limpia con strip(), valida y hace el INSERT
        origen, destino, peso = insertar_conexion(origen or "",
                                                  destino or "", peso)
    except ValueError as error:
        st.warning(f"Revisa los datos: {error}.", icon=":material/edit:")
        return
    except ConexionDuplicadaError as error:
        st.warning(f"No se guardo: {error}. Para cambiar su peso usa la "
                   "pestana "
                   "'Editar / eliminar'.", icon=":material/content_copy:")
        return
    except ErrorBaseDatos as error:
        st.error(f"Error de base de datos: {error}",
                 icon=":material/database:")
        return

    # la base cambio: se actualiza la memoria RAM
    if sincronizar_memoria():
        st.toast(f"Conexion {origen} - {destino} (peso {peso:g}) guardada "
                 "en nodos.db", icon=":material/check_circle:")
        st.rerun()


# ----------------------------------------------------------
# Pestana 2: ver la red (Read)
# ----------------------------------------------------------
def mostrar_red(grafo: Grafo, conexiones: list[dict]) -> None:
    """Mapa del grafo y tabla con los registros de la base."""
    if len(conexiones) == 0:
        st.info("No hay conexiones. Agrega una en la primera pestana.",
                icon=":material/info:")
        return

    col_grafo, col_tabla = st.columns([3, 2], gap="medium")
    with col_grafo:
        with st.container(border=True):
            st.subheader("Mapa de la red", icon=":material/hub:")
            st.graphviz_chart(dibujar_grafo(grafo.aristas(), []),
                              width="stretch", height=ALTO_MAPA,
                              alt="Grafo de la red de transporte")
    with col_tabla:
        with st.container(border=True):
            st.subheader("Registros en nodos.db",
                         icon=":material/table_rows:")
            st.dataframe(
                conexiones, hide_index=True, width="stretch",
                column_config={
                    "id_conexion": st.column_config.NumberColumn("ID"),
                    "origen": "Origen",
                    "destino": "Destino",
                    "peso": st.column_config.NumberColumn(
                        "Peso", format="%.1f"),
                },
                alt="Tabla de conexiones guardadas",
            )
            st.caption("Consulta con JOIN entre las tablas conexiones y "
                       "nodos.")

    avisos = st.session_state.avisos
    if len(avisos) > 0:
        with st.expander(f"Filas del CSV anterior que no se migraron "
                         f"({len(avisos)})", icon=":material/warning:"):
            for mensaje in avisos:
                st.warning(mensaje, icon=":material/warning:")


# ----------------------------------------------------------
# Pestana 3: editar o eliminar (Update / Delete)
# ----------------------------------------------------------
def describir(conexion: dict) -> str:
    """Texto corto de una conexion para mostrarla en la lista."""
    return (f"#{conexion['id_conexion']}  {conexion['origen']} - "
            f"{conexion['destino']}  (peso {conexion['peso']:g})")


def mostrar_editar(conexiones: list[dict]) -> None:
    """Permite cambiar el peso de una conexion o borrarla."""
    if len(conexiones) == 0:
        st.info("No hay conexiones para editar.", icon=":material/info:")
        return

    st.subheader("Editar o eliminar una conexion", icon=":material/edit:")
    elegida = st.selectbox("Conexion", conexiones, format_func=describir)
    # la key incluye el id para que el valor cambie al elegir otra
    nuevo_peso = st.number_input("Nuevo peso", min_value=0.1,
                                 value=float(elegida["peso"]), step=0.5,
                                 format="%.1f",
                                 key=f"peso_{elegida['id_conexion']}")
    with st.container(horizontal=True):
        guardar = st.button("Guardar peso", icon=":material/save:",
                            type="primary")
        borrar = st.button("Eliminar conexion", icon=":material/delete:")
    if not (guardar or borrar):
        return

    try:
        if guardar:
            actualizar_peso(elegida["id_conexion"], nuevo_peso)
            mensaje = f"Peso actualizado a {nuevo_peso:g}"
        else:
            eliminar_conexion(elegida["id_conexion"])
            mensaje = (f"Conexion {elegida['origen']} - "
                       f"{elegida['destino']} eliminada")
    except ValueError as error:
        st.warning(f"Revisa los datos: {error}.", icon=":material/edit:")
        return
    except ErrorBaseDatos as error:
        st.error(f"Error de base de datos: {error}",
                 icon=":material/database:")
        return

    if sincronizar_memoria():
        st.toast(mensaje, icon=":material/check_circle:")
        st.rerun()


# ----------------------------------------------------------
# Pestana 4: ruta mas corta (Dijkstra)
# ----------------------------------------------------------
def mostrar_ruta(grafo: Grafo) -> None:
    """Selectores con los nodos en memoria y calculo de la ruta."""
    nodos = sorted(grafo.nodos)
    if len(nodos) < 2:
        st.info("Se necesitan al menos dos nodos. Agrega conexiones "
                "primero.", icon=":material/info:")
        return

    # los selectores se llenan con los nodos guardados en session_state
    with st.form("form_ruta"):
        c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        inicio = c1.selectbox("Nodo de inicio", nodos, index=None,
                              placeholder="Elige un nodo")
        fin = c2.selectbox("Nodo de destino", nodos, index=None,
                           placeholder="Elige un nodo")
        calcular = c3.form_submit_button("Calcular ruta",
                                         icon=":material/play_arrow:",
                                         type="primary", width="stretch")
    if not calcular:
        return

    try:
        if inicio is None or fin is None:
            raise ValueError("elige el nodo de inicio y el de destino")
        if inicio == fin:
            raise ValueError("el inicio y el destino deben ser distintos")
        ruta, peso_total = Dijkstra(grafo).calcular(inicio, fin)
    except ValueError as error:
        st.warning(f"Revisa los datos: {error}.", icon=":material/edit:")
        return
    except KeyError as error:
        st.error(f"El nodo {error} ya no existe. Recarga los datos.",
                 icon=":material/wrong_location:")
        return

    if len(ruta) == 0:
        st.error(f"No existe una ruta entre {inicio} y {fin}",
                 icon=":material/wrong_location:")
        return
    mostrar_resultado_ruta(grafo, ruta, peso_total)


def mostrar_resultado_ruta(grafo: Grafo, ruta: list[str],
                           peso_total: float) -> None:
    """Muestra la ruta encontrada: recorrido, metricas, mapa y tramos."""
    st.markdown(" :material/arrow_forward: ".join(
        f":primary-badge[{nodo}]" for nodo in ruta))

    with st.container(horizontal=True):
        st.metric(":material/scale: Peso total", f"{peso_total:g}",
                  border=True)
        st.metric(":material/pin_drop: Paradas", len(ruta), border=True)
        st.metric(":material/linear_scale: Tramos", len(ruta) - 1,
                  border=True)

    col_grafo, col_tramos = st.columns([3, 2], gap="medium")
    with col_grafo:
        with st.container(border=True):
            st.graphviz_chart(
                dibujar_grafo(grafo.aristas(), ruta), width="stretch",
                height=ALTO_MAPA,
                alt=f"Ruta mas corta de {ruta[0]} a {ruta[-1]}")
    with col_tramos:
        # detalle de cada tramo como lista de diccionarios
        tramos = [{"Tramo": f"{a} → {b}", "Peso": grafo.nodos[a].vecinos[b]}
                  for a, b in zip(ruta, ruta[1:])]
        peso_max = max([t["Peso"] for t in tramos] + [1])
        st.dataframe(
            tramos, hide_index=True, width="stretch",
            column_config={
                "Peso": st.column_config.ProgressColumn(
                    "Peso", format="%.1f", min_value=0,
                    max_value=peso_max),
            },
            alt="Detalle de los tramos de la ruta",
        )


# ----------------------------------------------------------
# Programa principal
# ----------------------------------------------------------
def main() -> None:
    """Arma la pagina completa."""
    st.set_page_config(page_title="Red de transporte",
                       page_icon=":material/route:", layout="wide")
    mostrar_encabezado()
    cargar_en_sesion()
    mostrar_barra_lateral()   # puede recargar la memoria desde la base

    grafo = st.session_state.grafo
    conexiones = st.session_state.conexiones
    mostrar_resumen(grafo)

    tab_agregar, tab_red, tab_editar, tab_ruta = st.tabs([
        ":material/add_circle: Registrar conexion",
        ":material/hub: Ver red",
        ":material/edit: Editar / eliminar",
        ":material/directions: Ruta mas corta",
    ])
    with tab_agregar:
        mostrar_agregar(grafo)
    with tab_red:
        mostrar_red(grafo, conexiones)
    with tab_editar:
        mostrar_editar(conexiones)
    with tab_ruta:
        mostrar_ruta(grafo)


main()
