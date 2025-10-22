import threading
import time
from modelos.grafo import construir_grafo, analizar_grafo

class ProcesadorTareas:
    """
    Gestiona el procesamiento asíncrono de tareas de análisis de grafos
    """
    
    def __init__(self):
        self.tareas = {}
        self.resultados = {}
    
    def iniciar_tarea(self, id_tarea, ruta_archivo, texto_datos, es_archivo=True, 
                      es_dirigido=False, tiene_pesos=False, algoritmo_comunidades='louvain'):
        """
        Inicia una tarea de procesamiento en segundo plano.
        
        Args:
            id_tarea: Identificador único de la tarea
            ruta_archivo: Ruta del archivo (si es_archivo=True)
            texto_datos: Texto con los datos (si es_archivo=False)
            es_archivo: Indica si la fuente es un archivo
            es_dirigido: Indica si el grafo es dirigido
            tiene_pesos: Indica si las aristas tienen pesos
            algoritmo_comunidades: Algoritmo para detección de comunidades
        """
        self.tareas[id_tarea] = {
            'estado': 'iniciado',
            'progreso': 0,
            'mensaje': 'Iniciando procesamiento',
            'tiempo_inicio': time.time()
        }
        
        # Crear hilo para procesamiento asíncrono
        hilo = threading.Thread(
            target=self._procesar_tarea,
            args=(id_tarea, ruta_archivo, texto_datos, es_archivo, es_dirigido, tiene_pesos, algoritmo_comunidades)
        )
        hilo.daemon = True
        hilo.start()
    
    def _procesar_tarea(self, id_tarea, ruta_archivo, texto_datos, es_archivo, 
                        es_dirigido, tiene_pesos, algoritmo_comunidades):
        """
        Procesa una tarea de análisis de grafo.
        
        Args:
            (mismos parámetros que iniciar_tarea)
        """
        try:
            # Actualizar estado
            self._actualizar_estado(id_tarea, 'procesando', 10, 'Construyendo grafo...')
            
            # Construir grafo
            fuente = ruta_archivo if es_archivo else texto_datos
            grafo = construir_grafo(fuente, es_archivo, es_dirigido, tiene_pesos)
            
            # Verificar tamaño del grafo
            num_nodos = grafo.number_of_nodes()
            self._actualizar_estado(
                id_tarea, 
                'procesando', 
                30, 
                f'Grafo construido con {num_nodos} nodos y {grafo.number_of_edges()} aristas. Analizando...'
            )
            
            # Aplicar muestreo si es necesario para grafos muy grandes
            if num_nodos > 10000:
                self._actualizar_estado(
                    id_tarea, 
                    'procesando', 
                    40, 
                    'Grafo muy grande, aplicando muestreo...'
                )
                grafo = self._aplicar_muestreo(grafo)
            
            # Analizar grafo
            self._actualizar_estado(id_tarea, 'procesando', 50, 'Detectando comunidades...')
            resultados = analizar_grafo(grafo, algoritmo_comunidades)
            
            # Guardar resultados
            self.resultados[id_tarea] = resultados
            
            # Marcar como completado
            self._actualizar_estado(
                id_tarea, 
                'completado', 
                100, 
                f'Análisis completado. Se encontraron {len(resultados["comunidades"])} comunidades.'
            )
            
        except Exception as e:
            self._actualizar_estado(
                id_tarea, 
                'error', 
                0, 
                f'Error durante el procesamiento: {str(e)}'
            )
    
    def _actualizar_estado(self, id_tarea, estado, progreso, mensaje):
        """
        Actualiza el estado de una tarea.
        
        Args:
            id_tarea: Identificador de la tarea
            estado: Nuevo estado ('iniciado', 'procesando', 'completado', 'error')
            progreso: Porcentaje de progreso (0-100)
            mensaje: Mensaje descriptivo del estado
        """
        if id_tarea in self.tareas:
            self.tareas[id_tarea].update({
                'estado': estado,
                'progreso': progreso,
                'mensaje': mensaje,
                'tiempo_actualizacion': time.time()
            })
    
    def obtener_estado(self, id_tarea):
        """
        Obtiene el estado actual de una tarea.
        
        Args:
            id_tarea: Identificador de la tarea
        
        Returns:
            Diccionario con el estado actual
        """
        if id_tarea in self.tareas:
            return self.tareas[id_tarea]
        return {
            'estado': 'no_encontrado',
            'progreso': 0,
            'mensaje': 'Tarea no encontrada'
        }
    
    def obtener_resultados(self, id_tarea):
        """
        Obtiene los resultados de una tarea completada.
        
        Args:
            id_tarea: Identificador de la tarea
        
        Returns:
            Resultados del análisis o None si no está disponible
        """
        return self.resultados.get(id_tarea)
    
    def _aplicar_muestreo(self, G):
        """
        Aplica técnicas de muestreo para reducir el tamaño del grafo.
        
        Args:
            G: Grafo original
        
        Returns:
            Grafo reducido
        """
        import networkx as nx
        
        # Si el grafo tiene menos de 10,000 nodos, devolver el original
        if G.number_of_nodes() <= 10000:
            return G
        
        # Para grafos muy grandes, aplicar muestreo aleatorio de nodos
        # pero intentar preservar la estructura de comunidades
        
        # Método 1: Muestreo por paseo aleatorio
        sampled_nodes = list(nx.random_walk(G, list(G.nodes())[0], 5000))
        subgrafo = G.subgraph(sampled_nodes)
        
        # Si el muestreo resultó en un grafo desconectado, 
        # tomar los componentes más grandes
        if not nx.is_connected(subgrafo.to_undirected()):
            componentes = list(nx.connected_components(subgrafo.to_undirected()))
            if componentes:
                # Tomar el componente más grande
                componente_principal = max(componentes, key=len)
                subgrafo = G.subgraph(componente_principal)
        
        return subgrafo