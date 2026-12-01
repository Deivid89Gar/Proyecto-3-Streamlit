# Titulo: grafos.py - Clases Nodo, Grafo y Dijkstra (Proyecto 4)
# Autor: David Garcia Magallon
# Fecha: 30 de noviembre de 2026
# Descripcion: Estructura del grafo, reglas de validacion y Dijkstra.

"""Logica del grafo: no imprime, no dibuja y no toca la base de datos.

Solo valida datos, guarda el grafo en memoria y calcula rutas.
"""


# ----------------------------------------------------------
# Reglas de validacion (las usan db_handler.py y app.py)
# ----------------------------------------------------------
def validar_nodo(texto: str) -> str:
    """Limpia el nombre de un nodo y lo regresa en mayusculas.

    Lanza ValueError si esta vacio o tiene simbolos (solo se permiten
    letras y numeros).
    """
    nombre = str(texto).strip().upper()
    if nombre == "":
        raise ValueError("el nombre del nodo no puede estar vacio")
    if not nombre.isalnum():
        raise ValueError(f"'{nombre}' solo puede tener letras y numeros")
    return nombre


def validar_peso(valor: float | str) -> float:
    """Convierte el valor a un peso valido (numero mayor que cero).

    Lanza ValueError si no es numero o si es cero o negativo, porque
    Dijkstra no funciona bien con distancias asi.
    """
    try:
        peso = float(valor)
    except ValueError:
        raise ValueError(f"'{valor}' no es un numero (ej: 4 o 2.5)") from None
    except TypeError:
        raise ValueError("el peso no puede estar vacio") from None
    if peso <= 0:
        raise ValueError("el peso debe ser mayor que cero")
    return peso


def validar_conexion(texto_origen: str, texto_destino: str,
                     valor_peso: float | str) -> tuple[str, str, float]:
    """Valida una conexion completa y regresa (origen, destino, peso).

    Lanza ValueError con un mensaje claro si algun dato no es valido.
    """
    origen = validar_nodo(texto_origen)
    destino = validar_nodo(texto_destino)
    if origen == destino:
        raise ValueError("el origen y el destino deben ser distintos")
    peso = validar_peso(valor_peso)
    return origen, destino, peso


# ----------------------------------------------------------
# Clases del grafo
# ----------------------------------------------------------
class Nodo:
    """Representa una parada (nodo) de la red de transporte."""

    def __init__(self, nombre: str) -> None:
        """Crea un nodo con su nombre y sin vecinos."""
        self.nombre = nombre
        self.vecinos: dict[str, float] = {}

    def agregar_vecino(self, vecino: str, peso: float) -> None:
        """Guarda un vecino; si ya existia se conserva el menor peso."""
        if vecino not in self.vecinos or peso < self.vecinos[vecino]:
            self.vecinos[vecino] = peso


class Grafo:
    """Guarda todos los nodos de la red y sus conexiones."""

    def __init__(self) -> None:
        """Crea un grafo vacio."""
        self.nodos: dict[str, Nodo] = {}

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

    def aristas(self) -> list[tuple[str, str, float]]:
        """Regresa cada conexion una sola vez como (origen, destino, peso)."""
        resultado = []
        for nombre, nodo in sorted(self.nodos.items()):
            for vecino, peso in sorted(nodo.vecinos.items()):
                if nombre < vecino:   # evita repetir A-B y B-A
                    resultado.append((nombre, vecino, peso))
        return resultado


class Dijkstra:
    """Calcula la ruta mas corta entre dos nodos de un grafo."""

    def __init__(self, grafo: Grafo) -> None:
        """Guarda el grafo con el que se va a trabajar."""
        self.grafo = grafo

    def calcular(self, inicio: str, fin: str) -> tuple[list[str], float]:
        """Regresa (ruta, peso_total). Si no hay ruta regresa ([], -1).

        Lanza KeyError si inicio o fin no existen en el grafo.
        """
        if inicio not in self.grafo.nodos:
            raise KeyError(inicio)
        if fin not in self.grafo.nodos:
            raise KeyError(fin)

        distancias: dict[str, float] = {}
        anteriores: dict[str, str | None] = {}
        visitados: set[str] = set()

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
            visitados.add(actual)

            # revisar si por el nodo actual se llega mas rapido
            for vecino, peso in self.grafo.nodos[actual].vecinos.items():
                nueva_distancia = distancias[actual] + peso
                if nueva_distancia < distancias[vecino]:
                    distancias[vecino] = nueva_distancia
                    anteriores[vecino] = actual

        if distancias[fin] == float("inf"):
            return [], -1

        # reconstruir la ruta de atras para adelante
        ruta: list[str] = []
        paso: str | None = fin
        while paso is not None:
            ruta.insert(0, paso)
            paso = anteriores[paso]
        return ruta, distancias[fin]
