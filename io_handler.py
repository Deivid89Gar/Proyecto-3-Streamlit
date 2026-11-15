# Titulo: io_handler.py - Lectura y escritura de nodos.csv (Proyecto 3)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Persistencia del grafo en CSV con manejo de excepciones.

"""Funciones de archivos que usan tanto main.py como app.py."""

import csv
import os

from grafo import Grafo, validar_conexion

# El CSV se busca junto a este archivo, sin importar desde donde se
# ejecute el programa.
RUTA_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "nodos.csv")
ENCABEZADOS = ["Origen", "Destino", "Peso"]


def guardar_conexion(origen: str, destino: str, peso: float,
                     ruta: str = RUTA_CSV) -> None:
    """Agrega una conexion ya validada al final del CSV (modo 'a').

    Puede lanzar PermissionError si el archivo esta abierto en Excel.
    """
    existe = os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        # si el archivo es nuevo primero se escriben los encabezados
        if not existe:
            escritor.writerow(ENCABEZADOS)
        escritor.writerow([origen, destino, peso])


def leer_csv(ruta: str = RUTA_CSV) -> tuple[Grafo, list[str]]:
    """Lee el CSV y regresa (grafo, errores).

    Cada fila se valida con las mismas reglas que el formulario; las
    filas con errores se omiten y su mensaje se guarda en la lista.
    Si el archivo no existe se lanza FileNotFoundError para que quien
    llame decida como avisarlo.
    """
    grafo = Grafo()
    errores: list[str] = []   # mensajes de las filas que se omitieron

    # utf-8-sig por si el archivo se guardo desde Excel
    with open(ruta, "r", newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        # la fila 1 son los encabezados, los datos empiezan en la 2
        for numero_fila, fila in enumerate(lector, start=2):
            try:
                valores = [fila[columna] for columna in ENCABEZADOS]
                if None in valores:
                    raise ValueError("a la fila le faltan columnas")
                origen, destino, peso = validar_conexion(*valores)
                grafo.agregar_arista(origen, destino, peso)
            except KeyError as error:
                errores.append(f"Fila {numero_fila}: no existe la "
                               f"columna {error}")
            except ValueError as error:
                errores.append(f"Fila {numero_fila}: {error}")

    return grafo, errores
