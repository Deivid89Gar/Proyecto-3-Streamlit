# Titulo: test_grafo.py - Pruebas automaticas del proyecto (Proyecto 3)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Verifica validaciones, Grafo, Dijkstra y lectura del CSV.

"""Ejecutar con:  py -m unittest -v"""

import os
import tempfile
import unittest

from grafo import Dijkstra, Grafo, validar_conexion
from io_handler import guardar_conexion, leer_csv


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
        self.assertEqual(validar_conexion(" a ", "b", "2.5"),
                         ("A", "B", 2.5))

    def test_peso_no_numerico(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("A", "B", "cinco")

    def test_peso_negativo(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("A", "B", "-4")

    def test_nodo_vacio(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("", "B", "3")

    def test_mismo_origen_y_destino(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion("A", "a", "3")

    def test_nodo_con_simbolos(self) -> None:
        with self.assertRaises(ValueError):
            validar_conexion('A"', "B", "3")


class PruebasGrafo(unittest.TestCase):
    """Comportamiento de Grafo y Dijkstra."""

    def test_conexion_repetida_conserva_menor_peso(self) -> None:
        grafo = Grafo()
        grafo.agregar_arista("C", "D", 8)
        grafo.agregar_arista("D", "C", 3)
        grafo.agregar_arista("C", "D", 5)
        self.assertEqual(grafo.aristas(), [("C", "D", 3)])

    def test_ruta_mas_corta(self) -> None:
        ruta, peso = Dijkstra(crear_grafo_ejemplo()).calcular("A", "B")
        self.assertEqual(ruta, ["A", "C", "B"])   # 2 + 1 es menor que 4
        self.assertEqual(peso, 3)

    def test_sin_ruta(self) -> None:
        ruta, peso = Dijkstra(crear_grafo_ejemplo()).calcular("A", "X")
        self.assertEqual(ruta, [])
        self.assertEqual(peso, -1)

    def test_nodo_inexistente(self) -> None:
        with self.assertRaises(KeyError):
            Dijkstra(crear_grafo_ejemplo()).calcular("A", "QQ")


class PruebasCSV(unittest.TestCase):
    """Lectura y escritura con un CSV temporal (no toca nodos.csv)."""

    def setUp(self) -> None:
        carpeta = tempfile.mkdtemp()
        self.ruta = os.path.join(carpeta, "prueba.csv")

    def test_guardar_y_leer(self) -> None:
        guardar_conexion("A", "B", 4.0, self.ruta)
        guardar_conexion("B", "C", 1.0, self.ruta)
        grafo, errores = leer_csv(self.ruta)
        self.assertEqual(grafo.aristas(),
                         [("A", "B", 4.0), ("B", "C", 1.0)])
        self.assertEqual(errores, [])

    def test_filas_malas_se_omiten(self) -> None:
        with open(self.ruta, "w", encoding="utf-8") as archivo:
            archivo.write("Origen,Destino,Peso\nA,B,4\nB,C,cinco\n,D,3\n")
        grafo, errores = leer_csv(self.ruta)
        self.assertEqual(len(grafo.aristas()), 1)
        self.assertEqual(len(errores), 2)

    def test_archivo_inexistente(self) -> None:
        with self.assertRaises(FileNotFoundError):
            leer_csv(self.ruta)


if __name__ == "__main__":
    unittest.main()
