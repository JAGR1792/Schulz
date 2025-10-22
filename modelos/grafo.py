import csv
import networkx as nx
import pandas as pd
import io

def construir_grafo(fuente, es_archivo=True, es_dirigido=False, tiene_pesos=False):
    """
    Construye un grafo a partir de los datos de entrada.
    
    Args:
        fuente: Ruta del archivo o texto con los datos
        es_archivo: Indica si la fuente es un archivo o texto
        es_dirigido: Indica si el grafo es dirigido
        tiene_pesos: Indica si las aristas tienen pesos
    
    Returns:
        Un grafo de NetworkX
    """
    if es_dirigido:
        G = nx.DiGraph()
    else:
        G = nx.Graph()
    
    try:
        if es_archivo:
            # teknologia
            extension = fuente.lower().split('.')[-1]
            
            if extension == 'csv':
                # Intentar leer como CSV
                df = pd.read_csv(fuente)
                
                # Verificar el formato de las columnas
                if len(df.columns) >= 2:
                    source_col = df.columns[0]
                    target_col = df.columns[1]
                    
                    if tiene_pesos and len(df.columns) >= 3:
                        weight_col = df.columns[2]
                        for _, row in df.iterrows():
                            G.add_edge(row[source_col], row[target_col], peso=float(row[weight_col]))
                    else:
                        for _, row in df.iterrows():
                            G.add_edge(row[source_col], row[target_col])
            else:
                # Leer como archivo de texto genérico
                with open(fuente, 'r') as f:
                    contenido = f.read()
                G = _procesar_texto(contenido, G, tiene_pesos)
        else:
            # Procesar texto pegado directamente
            G = _procesar_texto(fuente, G, tiene_pesos)
        
        return G
    
    except Exception as e:
        raise ValueError(f"Error al construir el grafo: {str(e)}")

def _procesar_texto(texto, G, tiene_pesos):
    """
    Procesa el texto para añadir aristas al grafo.
    
    Args:
        texto: Texto con datos de aristas
        G: Grafo
        tiene_pesos: Indica si las aristas tienen pesos
    
    Returns:
        Grafo actualizado
    """
    lineas = texto.strip().split('\n')
    
    for linea in lineas:
        if not linea.strip():
            continue
            
        # Verificar si está en formato CSV o espacio-separado
        if ',' in linea:
            partes = linea.split(',')
        else:
            partes = linea.split()
        
        if len(partes) >= 2:
            source = partes[0].strip()
            target = partes[1].strip()
            
            if tiene_pesos and len(partes) >= 3:
                try:
                    peso = float(partes[2].strip())
                    G.add_edge(source, target, peso=peso)
                except ValueError:
                    # Si no se puede convertir a float, añadir sin peso
                    G.add_edge(source, target)
            else:
                G.add_edge(source, target)
    
    return G

def analizar_grafo(G, algoritmo_comunidades='louvain'):
    """
    Analiza el grafo para detectar comunidades y calcular centralidades.
    
    Args:
        G: Grafo a analizar
        algoritmo_comunidades: Algoritmo para detección de comunidades ('louvain' o 'greedy')
    
    Returns:
        Diccionario con resultados del análisis
    """
    resultado = {
        'nodos': [],
        'aristas': [],
        'nodos_datos': [],
        'comunidades': {},
        'top_influencers': []
    }
    
    # Verificar si el grafo está vacío
    if G.number_of_nodes() == 0:
        return resultado
    
    # Detectar comunidades
    if algoritmo_comunidades == 'louvain':
        from community import community_louvain
        particion = community_louvain.best_partition(G)
    else:  # greedy
        particion = detectar_comunidades_greedy(G)
    
    # Calcular centralidades
    degree_cent = nx.degree_centrality(G)

    # Para grafos más grandes, usar aproximación para no quemar el pc, que tiene solo 512mb de ram
    if G.number_of_nodes() > 1000:
        betweenness_cent = nx.approximation.betweenness_centrality(G)
    else:
        betweenness_cent = nx.betweenness_centrality(G)
    
    # Eigenvector centrality puede fallar en grafos dirigidos con ciclos
    try:
        eigenvector_cent = nx.eigenvector_centrality(G, max_iter=100)
    except:
        # Usar pagerank como alternativa
        eigenvector_cent = nx.pagerank(G)
    
    # Calcular puntuación de influencia combinada (con pesos normalizados)
    # aplicando ciencieas intermedias, como me vieron?
    max_deg = max(degree_cent.values()) if degree_cent else 1
    max_bet = max(betweenness_cent.values()) if betweenness_cent else 1
    max_eig = max(eigenvector_cent.values()) if eigenvector_cent else 1
    
    influencia = {}
    nodos_por_comunidad = {}
    
    # Procesar nodos
    for nodo in G.nodes():
        comunidad = particion[nodo]
        degree = degree_cent[nodo] / max_deg if max_deg > 0 else 0
        betweenness = betweenness_cent[nodo] / max_bet if max_bet > 0 else 0
        eigenvector = eigenvector_cent[nodo] / max_eig if max_eig > 0 else 0
        
        # Fórmula ponderada para puntuación de influencia
        # 40% eigenvector, 40% betweenness, 20% degree
        
        puntuacion_influencia = (0.4 * eigenvector + 0.4 * betweenness + 0.2 * degree)
        
        influencia[nodo] = puntuacion_influencia
        
        # Agrupar por comunidad
        if comunidad not in nodos_por_comunidad:
            nodos_por_comunidad[comunidad] = []
        
        nodos_por_comunidad[comunidad].append({
            'id': nodo,
            'puntuacion': puntuacion_influencia,
            'degree': degree,
            'betweenness': betweenness,
            'eigenvector': eigenvector
        })
        
        # Añadir a resultados
        resultado['nodos'].append({
            'id': nodo,
            'grupo': comunidad,
            'valor': puntuacion_influencia * 10  # Escalar para visualización
        })
        
        resultado['nodos_datos'].append({
            'nodo': nodo,
            'comunidad': comunidad,
            'degree': degree,
            'betweenness': betweenness,
            'eigenvector': eigenvector,
            'puntuacion_influencia': puntuacion_influencia
        })
    
    # Procesar aristas
    for origen, destino, datos in G.edges(data=True):
        peso = datos.get('peso', 1)
        resultado['aristas'].append({
            'source': origen,
            'target': destino,
            'valor': peso
        })
    
    # Top influencers por comunidad
    for comunidad, nodos in nodos_por_comunidad.items():
        nodos_ordenados = sorted(nodos, key=lambda x: x['puntuacion'], reverse=True)
        resultado['comunidades'][comunidad] = nodos_ordenados[:10]  # Top 10 por comunidad
    
    # Top influencers globales
    top_global = sorted(
        [{'id': nodo, 'puntuacion': valor} for nodo, valor in influencia.items()],
        key=lambda x: x['puntuacion'],
        reverse=True
    )
    resultado['top_influencers'] = top_global[:20]  # Top 20 global
    
    return resultado

def detectar_comunidades_greedy(G):
    """
    Implementa el algoritmo de detección de comunidades por optimización greedy de modularidad.
    
    Args:
        G: Grafo a analizar
    
    Returns:
        Diccionario con asignación de comunidades
    """
    import community as community_louvain
    
    # Clonar el grafo para no modificar el original
    G_undirected = G.to_undirected()
    
    # Inicialmente cada nodo está en su propia comunidad
    particion = {node: i for i, node in enumerate(G_undirected.nodes())}
    
    # Algoritmo greedy
    mejora = True
    while mejora:
        mejora = False
        for nodo in G_undirected.nodes():
            comunidad_actual = particion[nodo]
            comunidades_vecinas = {}
            
            # Obtener todas las comunidades vecinas
            for vecino in G_undirected.neighbors(nodo):
                comunidad_vecina = particion[vecino]
                if comunidad_vecina not in comunidades_vecinas:
                    comunidades_vecinas[comunidad_vecina] = 0
                comunidades_vecinas[comunidad_vecina] += 1
            
            # Calcular la mejor comunidad para este nodo
            mejor_comunidad = comunidad_actual
            max_ganancia = 0
            
            for comunidad, peso in comunidades_vecinas.items():
                if comunidad != comunidad_actual and peso > max_ganancia:
                    max_ganancia = peso
                    mejor_comunidad = comunidad
            
            # Si encontramos una mejor comunidad, actualizamos
            if mejor_comunidad != comunidad_actual:
                particion[nodo] = mejor_comunidad
                mejora = True
    
    return particion