class NodoGenerico:
    def __init__(self, nombre):
        self.nombre = nombre
        self.hijos = []

    def agregar_hijo(self, hijo):
        self.hijos.append(hijo)

def mostrar(nodo, nivel=0):
    print("  " * nivel + nodo.nombre)
    for hijo in nodo.hijos:
        mostrar(hijo, nivel + 1)

def construir_arbol(categorias):
    raiz = NodoGenerico("Categorías")
    
    # 1. Crear mapa id -> NodoGenerico
    nodos_dict = {c.id: NodoGenerico(c.nombre) for c in categorias}
    
    # 2. Conectar nodos hijos con sus padres
    for c in categorias:
        nodo_actual = nodos_dict[c.id]
        if c.padre_id is None:
            raiz.agregar_hijo(nodo_actual)
        else:
            padre_nodo = nodos_dict.get(c.padre_id)
            if padre_nodo:
                padre_nodo.agregar_hijo(nodo_actual)
                
    return raiz


def buscar_nodo(raiz, nombre):
    """Busca un nodo por nombre en el árbol genérico (preorden)."""
    if raiz is None:
        return None
    if raiz.nombre == nombre:
        return raiz
    for hijo in raiz.hijos:
        encontrado = buscar_nodo(hijo, nombre)
        if encontrado is not None:
            return encontrado
    return None


def nombres_subarbol(nodo):
    """Devuelve el nombre del nodo y de todos sus descendientes (preorden)."""
    if nodo is None:
        return []
    nombres = [nodo.nombre]
    for hijo in nodo.hijos:
        nombres.extend(nombres_subarbol(hijo))
    return nombres


def _recolectar_nombres(nodo):
    nombres = [nodo.nombre]
    for hijo in nodo.hijos:
        nombres.extend(_recolectar_nombres(hijo))
    return nombres


def obtener_rama_nombres(raiz, nombre_objetivo):
    """Busca un nodo en el árbol genérico y devuelve su nombre y el de todos sus descendientes."""
    if raiz.nombre == nombre_objetivo:
        return _recolectar_nombres(raiz)
    for hijo in raiz.hijos:
        encontrado = obtener_rama_nombres(hijo, nombre_objetivo)
        if encontrado:
            return encontrado
    return []