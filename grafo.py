# Titulo: grafo.py - Clases Nodo, Grafo y Dijkstra (Proyecto 3)
# Autor: David Garcia Magallon
# Fecha: 14 de noviembre de 2026
# Descripcion: Estructura del grafo y algoritmo de ruta mas corta.

"""Logica del grafo: no imprime ni dibuja nada, solo calcula."""


class Nodo:
    """Representa una parada (nodo) de la red de transporte."""

    def __init__(self, nombre: str) -> None:
        """Crea un nodo con su nombre y sin vecinos."""
        self.nombre = nombre
        self.vecinos: dict = {}

    def agregar_vecino(self, vecino: str, peso: float) -> None:
        """Guarda un vecino y el peso para llegar a el."""
        self.vecinos[vecino] = peso


class Grafo:
    """Guarda todos los nodos de la red y sus conexiones."""

    def __init__(self) -> None:
        """Crea un grafo vacio."""
        self.nodos: dict = {}

    def agregar_nodo(self, nombre: str) -> None:
        """Agrega un nodo solo si todavia no existe."""
        if nombre not in self.nodos:
            self.nodos[nombre] = Nodo(nombre)

    def agregar_arista(self, origen: str, destino: str, peso: float) -> None:
        """Conecta dos nodos en ambos sentidos con su peso."""
        self.agregar_nodo(origen)
        self.agregar_nodo(destino)
        self.nodos[origen].agregar_vecino(destino, peso)
        self.nodos[destino].agregar_vecino(origen, peso)


class Dijkstra:
    """Calcula la ruta mas corta entre dos nodos de un grafo."""

    def __init__(self, grafo: Grafo) -> None:
        """Guarda el grafo con el que se va a trabajar."""
        self.grafo = grafo

    def calcular(self, inicio: str, fin: str) -> tuple:
        """Regresa (ruta, peso_total). Si no hay ruta regresa ([], -1).

        Lanza KeyError si inicio o fin no existen en el grafo.
        """
        if inicio not in self.grafo.nodos:
            raise KeyError(inicio)
        if fin not in self.grafo.nodos:
            raise KeyError(fin)

        distancias = {}
        anteriores = {}
        visitados = []

        # al inicio todas las distancias son infinitas
        for nombre in self.grafo.nodos:
            distancias[nombre] = float("inf")
            anteriores[nombre] = None
        distancias[inicio] = 0

        while len(visitados) < len(self.grafo.nodos):
            # buscar el nodo no visitado con la menor distancia
            actual = None
            menor = float("inf")
            for nombre in self.grafo.nodos:
                if nombre not in visitados and distancias[nombre] < menor:
                    menor = distancias[nombre]
                    actual = nombre

            # si ya no hay nodos alcanzables, terminamos
            if actual is None:
                break
            visitados.append(actual)

            # revisar si por el nodo actual se llega mas rapido
            for vecino, peso in self.grafo.nodos[actual].vecinos.items():
                nueva_distancia = distancias[actual] + peso
                if nueva_distancia < distancias[vecino]:
                    distancias[vecino] = nueva_distancia
                    anteriores[vecino] = actual

        if distancias[fin] == float("inf"):
            return [], -1

        # reconstruir la ruta de atras para adelante
        ruta = []
        paso = fin
        while paso is not None:
            ruta.insert(0, paso)
            paso = anteriores[paso]
        return ruta, distancias[fin]
