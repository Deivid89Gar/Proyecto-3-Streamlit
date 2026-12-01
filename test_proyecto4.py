# Titulo: test_proyecto4.py - Pruebas automaticas (Proyecto 4)
# Autor: David Garcia Magallon
# Fecha: 30 de noviembre de 2026
# Descripcion: Verifica validaciones, Grafo, Dijkstra y la base SQLite.

"""Ejecutar con:  py -m unittest -v

Las pruebas de base de datos usan un archivo temporal y no tocan
nodos.db.
"""

import os
import sqlite3
import tempfile
import unittest

from db_handler import (ConexionDuplicadaError, abrir_conexion,
                        actualizar_peso, cargar_red, consultar_conexiones,
                        eliminar_conexion, inicializar_bd, insertar_conexion)
from grafos import Dijkstra, Grafo, validar_conexion


def crear_grafo_ejemplo() -> Grafo:
    """Grafo pequeno: A-B-C forman un triangulo y X-Y estan aparte."""
    grafo = Grafo()
    grafo.agregar_arista("A", "B", 4)
    grafo.agregar_arista("A", "C", 2)
    grafo.agregar_arista("B", "C", 1)
    grafo.agregar_arista("X", "Y", 3)
    return grafo


class PruebasValidacion(unittest.TestCase):
    """Reglas de validar_conexion()."""

    def test_conexion_valida_se_limpia(self) -> None:
        self.assertEqual(validar_conexion(" a ", "b ", "2.5"),
                         ("A", "B", 2.5))

    def test_peso_cero_o_negativo(self) -> None:
        for peso in ("0", "-4", "cinco"):
            with self.assertRaises(ValueError):
                validar_conexion("A", "B", peso)

    def test_nodo_vacio(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("   ", "B", "3")

    def test_mismo_origen_y_destino(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("A", "a", "3")


class PruebasDijkstra(unittest.TestCase):
    """Comportamiento de Grafo y Dijkstra."""

    def test_ruta_mas_corta(self) -> None:
        ruta, peso = Dijkstra(crear_grafo_ejemplo()).calcular("A", "B")
        self.assertEqual(ruta, ["A", "C", "B"])   # 2 + 1 es menor que 4
        self.assertEqual(peso, 3)

    def test_sin_ruta(self) -> None:
        self.assertEqual(Dijkstra(crear_grafo_ejemplo()).calcular("A", "X"),
                         ([], -1))

    def test_nodo_inexistente(self) -> None:
        with self.assertRaises(KeyError):
            Dijkstra(crear_grafo_ejemplo()).calcular("A", "QQ")


class PruebasBaseDatos(unittest.TestCase):
    """Esquema, restricciones y CRUD sobre una base temporal."""

    def setUp(self) -> None:
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = os.path.join(carpeta.name, "prueba.db")
        self.csv = os.path.join(carpeta.name, "no_existe.csv")
        inicializar_bd(self.ruta, self.csv)

    def test_insertar_y_consultar_con_join(self) -> None:
        insertar_conexion(" a ", "b", 4, self.ruta)
        insertar_conexion("B", "C", 1, self.ruta)
        registros = consultar_conexiones(self.ruta)
        self.assertEqual([(r["origen"], r["destino"], r["peso"])
                          for r in registros],
                         [("A", "B", 4.0), ("B", "C", 1.0)])

    def test_nodos_no_se_repiten(self) -> None:
        insertar_conexion("A", "B", 4, self.ruta)
        insertar_conexion("A", "C", 2, self.ruta)
        with abrir_conexion(self.ruta) as conexion:
            total = conexion.execute(
                "SELECT COUNT(*) FROM nodos").fetchone()[0]
        self.assertEqual(total, 3)

    def test_conexion_duplicada_en_cualquier_sentido(self) -> None:
        insertar_conexion("A", "B", 4, self.ruta)
        with self.assertRaises(ConexionDuplicadaError):
            insertar_conexion("B", "A", 2, self.ruta)

    def test_peso_invalido_no_se_guarda(self) -> None:
        with self.assertRaises(ValueError):
            insertar_conexion("A", "B", 0, self.ruta)
        self.assertEqual(consultar_conexiones(self.ruta), [])

    def test_check_y_foreign_key_en_sql(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            with abrir_conexion(self.ruta) as conexion:
                conexion.execute("INSERT INTO conexiones (id_origen, "
                                 "id_destino, peso) VALUES (98, 99, 3)")
        insertar_conexion("A", "B", 4, self.ruta)
        with self.assertRaises(sqlite3.IntegrityError):
            with abrir_conexion(self.ruta) as conexion:
                conexion.execute("UPDATE conexiones SET peso = -1")

    def test_actualizar_y_eliminar(self) -> None:
        insertar_conexion("A", "B", 4, self.ruta)
        id_conexion = consultar_conexiones(self.ruta)[0]["id_conexion"]
        actualizar_peso(id_conexion, 9, self.ruta)
        grafo, _ = cargar_red(self.ruta)
        self.assertEqual(grafo.aristas(), [("A", "B", 9.0)])

        eliminar_conexion(id_conexion, self.ruta)
        grafo, registros = cargar_red(self.ruta)
        self.assertEqual(registros, [])
        with abrir_conexion(self.ruta) as conexion:
            nodos = conexion.execute(
                "SELECT COUNT(*) FROM nodos").fetchone()[0]
        self.assertEqual(nodos, 0)   # se borran los nodos huerfanos


class PruebasMigracion(unittest.TestCase):
    """Migracion del CSV de la Unidad 3 a SQLite."""

    def test_filas_malas_se_omiten_y_duplicados_menor_peso(self) -> None:
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta_csv = os.path.join(carpeta.name, "nodos.csv")
        with open(ruta_csv, "w", encoding="utf-8") as archivo:
            archivo.write("Origen,Destino,Peso\nA,B,4\nB,C,cinco\n"
                          ",D,3\nB,A,2\nC,D,0\n")
        avisos = inicializar_bd(os.path.join(carpeta.name, "m.db"),
                                ruta_csv)
        grafo, _ = cargar_red(os.path.join(carpeta.name, "m.db"))
        self.assertEqual(grafo.aristas(), [("A", "B", 2.0)])
        self.assertEqual(len(avisos), 3)


if __name__ == "__main__":
    unittest.main()
