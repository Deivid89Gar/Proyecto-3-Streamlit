# Titulo: main.py - Red de transporte en consola (Proyecto 2)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Menu de consola para registrar conexiones y usar Dijkstra.

"""Version de consola del proyecto. Ejecutar con:  python main.py"""

from grafo import Dijkstra, Grafo
from io_handler import RUTA_CSV, guardar_conexion, leer_csv


# ----------------------------------------------------------
# Carga del grafo (avisa en consola las filas omitidas)
# ----------------------------------------------------------
def cargar_grafo() -> Grafo:
    """Lee nodos.csv, arma el grafo y muestra las filas con errores."""
    try:
        grafo, conexiones, errores = leer_csv()
    except FileNotFoundError:
        print("Error: no se encontro el archivo", RUTA_CSV)
        return Grafo()
    except PermissionError:
        print("Error: no se pudo abrir nodos.csv. ¿Esta abierto en Excel?")
        return Grafo()

    print(len(conexiones), "conexiones cargadas.")
    for mensaje in errores:
        print("Omitida ->", mensaje)
    return grafo


# ----------------------------------------------------------
# Ingreso interactivo de datos (manejo de errores del usuario)
# ----------------------------------------------------------
def pedir_nodo(mensaje: str) -> str:
    """Pide el nombre de un nodo hasta que no este vacio."""
    nombre = input(mensaje).strip().upper()
    while nombre == "":
        print("Error: el nombre del nodo no puede estar vacio.")
        nombre = input(mensaje).strip().upper()
    return nombre


def pedir_peso() -> float:
    """Pide el peso hasta que sea un numero valido y no negativo."""
    while True:
        texto = input("Peso de la arista: ")
        try:
            peso = float(texto)
        except ValueError:
            print("Error: '" + texto + "' no es un numero. Ej: 4 o 2.5")
            continue
        if peso < 0:
            print("Error: el peso no puede ser negativo.")
            continue
        return peso


def agregar_conexion() -> None:
    """Pide origen, destino y peso, y los guarda en el CSV."""
    print("\n--- Agregar nueva conexion ---")
    origen = pedir_nodo("Nodo origen: ")
    destino = pedir_nodo("Nodo destino: ")
    peso = pedir_peso()
    try:
        guardar_conexion(origen, destino, peso)
        print("Conexion guardada en nodos.csv")
    except PermissionError:
        print("Error: no se pudo guardar. ¿nodos.csv esta abierto?")


# ----------------------------------------------------------
# Ejecucion del algoritmo de Dijkstra
# ----------------------------------------------------------
def calcular_ruta() -> None:
    """Carga el grafo del CSV y muestra la ruta mas corta."""
    print("\n--- Cargando nodos desde el CSV ---")
    grafo = cargar_grafo()

    if len(grafo.nodos) == 0:
        print("No hay nodos cargados, agrega conexiones primero.")
        return

    print("\nNodos disponibles:", ", ".join(sorted(grafo.nodos)))
    inicio = pedir_nodo("Nodo de inicio: ")
    fin = pedir_nodo("Nodo de destino: ")

    try:
        ruta, peso_total = Dijkstra(grafo).calcular(inicio, fin)
    except KeyError as error:
        print("Error: el nodo", error, "no existe en el grafo.")
        return

    if len(ruta) == 0:
        print("No existe una ruta entre", inicio, "y", fin)
    else:
        print("Ruta mas corta:", " -> ".join(ruta))
        print("Peso total:", peso_total)


# ----------------------------------------------------------
# Menu principal
# ----------------------------------------------------------
def main() -> None:
    """Muestra el menu y ejecuta la opcion elegida."""
    opcion = ""
    while opcion != "3":
        print("\n===== RED DE TRANSPORTE =====")
        print("1. Agregar conexion")
        print("2. Calcular ruta mas corta (Dijkstra)")
        print("3. Salir")
        opcion = input("Elige una opcion: ").strip()

        if opcion == "1":
            agregar_conexion()
        elif opcion == "2":
            calcular_ruta()
        elif opcion == "3":
            print("Fin del programa.")
        else:
            print("Opcion no valida, escribe 1, 2 o 3.")


if __name__ == "__main__":
    main()
