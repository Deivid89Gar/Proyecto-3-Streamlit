# Titulo: io_handler.py - Lectura y escritura de nodos.csv (Proyecto 3)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Persistencia del grafo en CSV con manejo de excepciones.

"""Funciones de archivos que usan tanto main.py como app.py."""

import csv
import os

from grafo import Grafo

# El CSV se busca junto a este archivo, sin importar desde donde se
# ejecute el programa.
RUTA_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "nodos.csv")
ENCABEZADOS = ["Origen", "Destino", "Peso"]


def guardar_conexion(origen: str, destino: str, peso: float,
                     ruta: str = RUTA_CSV) -> None:
    """Agrega una conexion al final del CSV (modo append 'a').

    Puede lanzar PermissionError si el archivo esta abierto en Excel.
    """
    existe = os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        # si el archivo es nuevo primero se escriben los encabezados
        if not existe:
            escritor.writerow(ENCABEZADOS)
        escritor.writerow([origen, destino, peso])


def leer_csv(ruta: str = RUTA_CSV) -> tuple:
    """Lee el CSV y regresa (grafo, conexiones_validas, errores).

    Las filas con errores se omiten y su mensaje se guarda en la lista
    de errores. Si el archivo no existe se lanza FileNotFoundError para
    que quien llame decida como avisarlo.
    """
    grafo = Grafo()
    conexiones = []   # filas buenas, para mostrarlas en una tabla
    errores = []      # mensajes de las filas que se omitieron

    # utf-8-sig por si el archivo se guardo desde Excel
    with open(ruta, "r", newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        numero_fila = 1
        for fila in lector:
            numero_fila = numero_fila + 1
            try:
                origen = fila["Origen"]
                destino = fila["Destino"]
                texto_peso = fila["Peso"]

                if origen is None or destino is None or texto_peso is None:
                    raise ValueError("a la fila le faltan columnas")

                origen = origen.strip().upper()
                destino = destino.strip().upper()
                if origen == "" or destino == "":
                    raise ValueError("falta el nodo origen o destino")

                peso = float(texto_peso)
                if peso < 0:
                    raise ValueError("el peso no puede ser negativo")

                grafo.agregar_arista(origen, destino, peso)
                conexiones.append(
                    {"Origen": origen, "Destino": destino, "Peso": peso}
                )

            except KeyError as error:
                errores.append(f"Fila {numero_fila}: no existe la "
                               f"columna {error}")
            except ValueError as error:
                errores.append(f"Fila {numero_fila}: {error}")

    return grafo, conexiones, errores
