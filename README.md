# Detector de Comunidades e Influencers

## Descripción
Esta aplicación web permite analizar debates online representados como grafos para identificar comunidades de opinión e influencers. Utiliza algoritmos de teoría de grafos para detectar estructuras de comunidad y calcular métricas de centralidad.

## Funcionalidades
- Carga de datos en formato CSV o texto plano
- Construcción de grafos (dirigidos o no dirigidos)
- Detección de comunidades mediante algoritmos Louvain y Greedy Modularity
- Cálculo de métricas de centralidad (degree, betweenness, eigenvector)
- Visualización interactiva del grafo
- Exportación de resultados en CSV/JSON

## Instalación

```bash
# Clonar el repositorio
git clone https://github.com/usuario/detector-comunidades.git
cd detector-comunidades

# Crear entorno virtual
python -m venv env
source env/bin/activate  # En Windows: env\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Iniciar la aplicación
python app.py
```

## Uso
1. Accede a la aplicación en http://localhost:5000
2. Carga tus datos en formato CSV o pega el texto directamente
3. Configura los parámetros del análisis
4. Visualiza y exporta los resultados

## Limitaciones y recomendaciones
- Para grafos con más de 5,000 nodos, se recomienda activar la opción de muestreo
- El tiempo de procesamiento puede aumentar significativamente para grafos muy densos
- Para análisis de betweenness en grafos grandes, considere usar la versión aproximada

## Estructura de archivos
- `app.py`: Aplicación principal Flask
- `modelos/`: Módulos para procesamiento de grafos y cálculos
- `templates/`: Plantillas HTML
- `static/`: Recursos estáticos (CSS, JS)