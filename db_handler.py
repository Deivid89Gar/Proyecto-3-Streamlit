# Titulo: db_handler.py - Persistencia en SQLite (Proyecto 4)
# Autor: David Garcia Magallon
# Fecha: 30 de noviembre de 2026
# Descripcion: Unico modulo que usa sqlite3 y pandas. Crea el esquema
#              normalizado (nodos y conexiones), migra el CSV anterior y
#              hace las operaciones CRUD con consultas parametrizadas.

"""Capa de datos del proyecto.

app.py nunca abre la base de datos: solo llama a estas funciones. Los
errores de sqlite3 se traducen a ErrorBaseDatos / ConexionDuplicadaError
para que la interfaz los muestre sin tener que importar sqlite3.
"""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager

import pandas as pd

from grafos import Grafo, validar_conexion, validar_peso

# Los archivos se buscan junto a este modulo, sin importar desde donde
# se ejecute el programa.
CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_DB = os.path.join(CARPETA, "nodos.db")
# CSV del Proyecto 3; solo se usa para la migracion inicial
RUTA_CSV_ANTERIOR = os.path.join(CARPETA, "nodos.csv")

# ----------------------------------------------------------
# Esquema normalizado
# ----------------------------------------------------------
# nodos: catalogo unico de ubicaciones (cada nombre se guarda una vez).
# conexiones: tramos que apuntan a nodos con llaves foraneas.
# El indice unico con min/max impide guardar A-B y tambien B-A.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS nodos (
    id_nodo INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  TEXT    NOT NULL UNIQUE CHECK (length(trim(nombre)) > 0)
);

CREATE TABLE IF NOT EXISTS conexiones (
    id_conexion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_origen   INTEGER NOT NULL,
    id_destino  INTEGER NOT NULL,
    peso        REAL    NOT NULL CHECK (peso > 0),
    CHECK (id_origen <> id_destino),
    FOREIGN KEY (id_origen)  REFERENCES nodos (id_nodo),
    FOREIGN KEY (id_destino) REFERENCES nodos (id_nodo)
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_conexiones_par
    ON conexiones (min(id_origen, id_destino),
                   max(id_origen, id_destino));
"""

# Consulta con JOIN: cambia los id por los nombres de origen y destino.
SQL_CONEXIONES = """
SELECT c.id_conexion,
       o.nombre AS origen,
       d.nombre AS destino,
       c.peso
FROM conexiones AS c
JOIN nodos AS o ON o.id_nodo = c.id_origen
JOIN nodos AS d ON d.id_nodo = c.id_destino
ORDER BY c.id_conexion
"""


# ----------------------------------------------------------
# Errores propios (los que app.py sabe mostrar)
# ----------------------------------------------------------
class ErrorBaseDatos(Exception):
    """No se pudo leer o escribir nodos.db."""


class ConexionDuplicadaError(ErrorBaseDatos):
    """La conexion ya existe (en cualquiera de los dos sentidos)."""


# ----------------------------------------------------------
# Conexion a la base de datos
# ----------------------------------------------------------
@contextmanager
def abrir_conexion(ruta: str = RUTA_DB) -> Iterator[sqlite3.Connection]:
    """Abre nodos.db con llaves foraneas activas y la cierra al final.

    Si el bloque termina bien se hace commit; si falla, la conexion se
    cierra sin commit y SQLite descarta los cambios (rollback).
    """
    # timeout: espera hasta 5 s si DBeaver tiene la base ocupada
    with closing(sqlite3.connect(ruta, timeout=5)) as conexion:
        conexion.execute("PRAGMA foreign_keys = ON")
        yield conexion
        conexion.commit()


def _id_nodo(conexion: sqlite3.Connection, nombre: str) -> int:
    """Regresa el id del nodo; si no existe lo crea en el catalogo."""
    fila = conexion.execute("SELECT id_nodo FROM nodos WHERE nombre = ?",
                            (nombre,)).fetchone()
    if fila is not None:
        return int(fila[0])
    cursor = conexion.execute("INSERT INTO nodos (nombre) VALUES (?)",
                              (nombre,))
    return int(cursor.lastrowid)


def _insertar(conexion: sqlite3.Connection, origen: str, destino: str,
              peso: float) -> None:
    """Inserta un tramo ya validado usando los id de sus nodos."""
    conexion.execute(
        "INSERT INTO conexiones (id_origen, id_destino, peso) "
        "VALUES (?, ?, ?)",
        (_id_nodo(conexion, origen), _id_nodo(conexion, destino), peso),
    )


# ----------------------------------------------------------
# Creacion de la base y migracion desde CSV
# ----------------------------------------------------------
def inicializar_bd(ruta: str = RUTA_DB,
                   ruta_csv: str = RUTA_CSV_ANTERIOR) -> list[str]:
    """Crea las tablas si no existen y, si estan vacias, migra el CSV.

    Regresa la lista de filas del CSV que no se pudieron migrar (vacia
    si la base ya tenia datos).
    """
    try:
        with abrir_conexion(ruta) as conexion:
            conexion.executescript(ESQUEMA)
            total = conexion.execute(
                "SELECT COUNT(*) FROM conexiones").fetchone()[0]
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo crear el esquema: {error}") \
            from error
    except sqlite3.DatabaseError as error:
        raise ErrorBaseDatos(f"nodos.db no es una base valida: {error}") \
            from error

    if total > 0 or not os.path.exists(ruta_csv):
        return []
    return migrar_csv(ruta_csv, ruta)


def migrar_csv(ruta_csv: str, ruta: str = RUTA_DB) -> list[str]:
    """Pasa las filas validas del CSV de la Unidad 3 a la base de datos.

    Las filas con errores se omiten y si una conexion se repite se
    guarda solo la de menor peso. Regresa los mensajes de las omitidas.
    """
    try:
        tabla = pd.read_csv(ruta_csv, dtype=str, keep_default_na=False,
                            encoding="utf-8-sig").fillna("")
    except pd.errors.ParserError as error:
        raise ErrorBaseDatos(f"el CSV tiene un formato invalido: {error}") \
            from error
    except UnicodeDecodeError as error:
        raise ErrorBaseDatos("el CSV no esta guardado en UTF-8") from error

    avisos: list[str] = []
    mejores: dict[tuple[str, str], tuple[str, str, float]] = {}
    # la fila 1 son los encabezados, los datos empiezan en la 2
    for numero, fila in enumerate(tabla.to_dict("records"), start=2):
        try:
            origen, destino, peso = validar_conexion(
                fila["Origen"], fila["Destino"], fila["Peso"])
        except KeyError as error:
            avisos.append(f"Fila {numero}: falta la columna {error}")
            continue
        except ValueError as error:
            avisos.append(f"Fila {numero}: {error}")
            continue
        par = (min(origen, destino), max(origen, destino))
        if par not in mejores or peso < mejores[par][2]:
            mejores[par] = (origen, destino, peso)

    try:
        with abrir_conexion(ruta) as conexion:
            for origen, destino, peso in mejores.values():
                _insertar(conexion, origen, destino, peso)
    except sqlite3.IntegrityError as error:
        raise ErrorBaseDatos(f"datos rechazados al migrar: {error}") \
            from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo migrar el CSV: {error}") \
            from error
    return avisos


# ----------------------------------------------------------
# CRUD de conexiones
# ----------------------------------------------------------
def insertar_conexion(texto_origen: str, texto_destino: str,
                      valor_peso: float | str,
                      ruta: str = RUTA_DB) -> tuple[str, str, float]:
    """Valida y guarda una conexion nueva. Regresa los datos limpios.

    Lanza ValueError si un dato no es valido, ConexionDuplicadaError si
    el tramo ya existe y ErrorBaseDatos si la base no responde.
    """
    # strip, mayusculas, campos no vacios y peso > 0
    origen, destino, peso = validar_conexion(texto_origen, texto_destino,
                                             valor_peso)
    try:
        with abrir_conexion(ruta) as conexion:
            _insertar(conexion, origen, destino, peso)
    except sqlite3.IntegrityError as error:
        if "UNIQUE" in str(error):
            raise ConexionDuplicadaError(
                f"la conexion {origen} - {destino} ya existe") from error
        raise ValueError(f"la base de datos rechazo el dato: {error}") \
            from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo guardar: {error}") from error
    return origen, destino, peso


def consultar_conexiones(ruta: str = RUTA_DB) -> list[dict]:
    """Lee los tramos con JOIN y los regresa como lista de diccionarios.

    Cada diccionario tiene: id_conexion, origen, destino y peso.
    """
    try:
        with abrir_conexion(ruta) as conexion:
            tabla = pd.read_sql_query(SQL_CONEXIONES, conexion)
    except pd.errors.DatabaseError as error:
        raise ErrorBaseDatos(f"no se pudo consultar: {error}") from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo abrir nodos.db: {error}") \
            from error
    return tabla.to_dict("records")


def actualizar_peso(id_conexion: int, valor_peso: float | str,
                    ruta: str = RUTA_DB) -> None:
    """Cambia el peso de una conexion existente."""
    peso = validar_peso(valor_peso)
    try:
        with abrir_conexion(ruta) as conexion:
            cursor = conexion.execute(
                "UPDATE conexiones SET peso = ? WHERE id_conexion = ?",
                (peso, id_conexion))
            if cursor.rowcount == 0:
                raise ErrorBaseDatos(f"no existe la conexion {id_conexion}")
    except sqlite3.IntegrityError as error:
        raise ValueError(f"la base de datos rechazo el peso: {error}") \
            from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo actualizar: {error}") from error


def eliminar_conexion(id_conexion: int, ruta: str = RUTA_DB) -> None:
    """Borra una conexion y los nodos que se quedan sin conexiones."""
    try:
        with abrir_conexion(ruta) as conexion:
            conexion.execute("DELETE FROM conexiones WHERE id_conexion = ?",
                             (id_conexion,))
            conexion.execute(
                "DELETE FROM nodos WHERE id_nodo NOT IN ("
                "SELECT id_origen FROM conexiones "
                "UNION SELECT id_destino FROM conexiones)")
    except sqlite3.IntegrityError as error:
        raise ErrorBaseDatos(f"no se pudo eliminar: {error}") from error
    except sqlite3.OperationalError as error:
        raise ErrorBaseDatos(f"no se pudo eliminar: {error}") from error


# ----------------------------------------------------------
# Datos listos para la interfaz
# ----------------------------------------------------------
def cargar_red(ruta: str = RUTA_DB) -> tuple[Grafo, list[dict]]:
    """Consulta los tramos (JOIN) y arma el grafo en memoria.

    Regresa (grafo, registros). Lanza ValueError si encuentra un dato
    invalido (por ejemplo, editado a mano desde DBeaver).
    """
    registros = consultar_conexiones(ruta)
    grafo = Grafo()
    for fila in registros:
        try:
            origen, destino, peso = validar_conexion(
                fila["origen"], fila["destino"], fila["peso"])
        except ValueError as error:
            raise ValueError(f"conexion {fila['id_conexion']}: {error}") \
                from error
        except KeyError as error:
            raise ErrorBaseDatos(f"falta la columna {error}") from error
        grafo.agregar_arista(origen, destino, peso)
    return grafo, registros


def exportar_csv(registros: list[dict]) -> str:
    """Convierte los registros a texto CSV para descargarlos."""
    tabla = pd.DataFrame(registros,
                         columns=["id_conexion", "origen", "destino", "peso"])
    return tabla.to_csv(index=False)
