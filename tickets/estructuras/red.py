from collections import deque
from .grafo import Grafo


def red_de_areas(areas):
    """Construye un grafo dirigido con las áreas y sus derivaciones."""
    lista_areas = list(areas)
    nombres = [area.nombre for area in lista_areas]
    grafo = Grafo(nombres, dirigido=True)
    for area in lista_areas:
        for destino in area.deriva_a.all():
            if destino.nombre in grafo.indices:
                grafo.agregar_arista(area.nombre, destino.nombre)
    return grafo


def ruta_mas_corta(red, desde, hasta):
    """Devuelve la lista de áreas con menos derivaciones entre desde y hasta (BFS)."""
    if desde not in red.indices or hasta not in red.indices:
        return []
    if desde == hasta:
        return [desde]

    cola = deque([desde])
    padres = {desde: None}

    while cola:
        actual = cola.popleft()
        if actual == hasta:
            ruta = []
            while actual is not None:
                ruta.append(actual)
                actual = padres[actual]
            ruta.reverse()
            return ruta
        for vecino in red.vecinos(actual):
            if vecino not in padres:
                padres[vecino] = actual
                cola.append(vecino)

    return []
