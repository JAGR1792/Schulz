import os
import json
import uuid
import time
import threading
from flask import Flask, render_template, request, jsonify, send_file, session
from werkzeug.utils import secure_filename
import pandas as pd
import tempfile

# Importar módulos propios
from modelos.grafo import construir_grafo, analizar_grafo
from modelos.procesador import ProcesadorTareas

app = Flask(__name__)
app.secret_key = 'clave_secreta_para_sesiones_12345'
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Límite de 16MB

# Almacena el estado de las tareas
gestor_tareas = ProcesadorTareas()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/cargar_datos', methods=['POST'])
def cargar_datos():
    try:
        tipo_entrada = request.form.get('tipo_entrada', 'archivo')
        id_tarea = str(uuid.uuid4())
        session['id_tarea'] = id_tarea
        
        # Determinar si es dirigido y si tiene pesos
        es_dirigido = request.form.get('es_dirigido', 'false') == 'true'
        tiene_pesos = request.form.get('tiene_pesos', 'false') == 'true'
        
        # Parámetros para detección de comunidades
        algoritmo_comunidades = request.form.get('algoritmo_comunidades', 'louvain')
        
        if tipo_entrada == 'archivo':
            if 'archivo_datos' not in request.files:
                return jsonify({'estado': 'error', 'mensaje': 'No se proporcionó ningún archivo'}), 400
            
            archivo = request.files['archivo_datos']
            if archivo.filename == '':
                return jsonify({'estado': 'error', 'mensaje': 'Nombre de archivo vacío'}), 400
            
            if archivo:
                nombre_archivo = secure_filename(archivo.filename)
                ruta_archivo = os.path.join(app.config['UPLOAD_FOLDER'], nombre_archivo)
                archivo.save(ruta_archivo)
                
                # Procesar de forma asíncrona
                gestor_tareas.iniciar_tarea(
                    id_tarea, 
                    ruta_archivo, 
                    None,
                    es_archivo=True, 
                    es_dirigido=es_dirigido, 
                    tiene_pesos=tiene_pesos,
                    algoritmo_comunidades=algoritmo_comunidades
                )
        else:
            # Procesar texto pegado
            texto_datos = request.form.get('texto_datos', '')
            if not texto_datos:
                return jsonify({'estado': 'error', 'mensaje': 'No se proporcionaron datos de texto'}), 400
            
            # Procesar de forma asíncrona
            gestor_tareas.iniciar_tarea(
                id_tarea, 
                None, 
                texto_datos,
                es_archivo=False, 
                es_dirigido=es_dirigido, 
                tiene_pesos=tiene_pesos,
                algoritmo_comunidades=algoritmo_comunidades
            )
        
        return jsonify({
            'estado': 'iniciado', 
            'mensaje': 'Procesamiento iniciado', 
            'id_tarea': id_tarea
        })
    
    except Exception as e:
        return jsonify({'estado': 'error', 'mensaje': f'Error: {str(e)}'}), 500

@app.route('/estado_tarea/<id_tarea>')
def estado_tarea(id_tarea):
    estado = gestor_tareas.obtener_estado(id_tarea)
    return jsonify(estado)

@app.route('/resultados/<id_tarea>')
def mostrar_resultados(id_tarea):
    estado = gestor_tareas.obtener_estado(id_tarea)
    if estado['estado'] == 'completado':
        return render_template(
            'resultados.html',
            id_tarea=id_tarea
        )
    else:
        return render_template(
            'error.html',
            mensaje="La tarea aún no ha finalizado o ha ocurrido un error"
        )

@app.route('/datos_grafo/<id_tarea>')
def datos_grafo(id_tarea):
    try:
        datos = gestor_tareas.obtener_resultados(id_tarea)
        if not datos:
            return jsonify({'estado': 'error', 'mensaje': 'No se encontraron datos para esta tarea'}), 404
        
        return jsonify(datos)
    except Exception as e:
        return jsonify({'estado': 'error', 'mensaje': f'Error al obtener datos: {str(e)}'}), 500

@app.route('/exportar/<id_tarea>/<formato>')
def exportar_datos(id_tarea, formato):
    try:
        datos = gestor_tareas.obtener_resultados(id_tarea)
        if not datos:
            return jsonify({'estado': 'error', 'mensaje': 'No se encontraron datos para esta tarea'}), 404
        
        # Crear DataFrame con los datos de nodos
        df_nodos = pd.DataFrame(datos['nodos_datos'])
        
        archivo_temp = os.path.join(app.config['UPLOAD_FOLDER'], f'resultados_{id_tarea}.{formato}')
        
        if formato == 'csv':
            df_nodos.to_csv(archivo_temp, index=False, encoding='utf-8')
            mimetype = 'text/csv'
        elif formato == 'json':
            with open(archivo_temp, 'w', encoding='utf-8') as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            mimetype = 'application/json'
        else:
            return jsonify({'estado': 'error', 'mensaje': 'Formato no soportado'}), 400
        
        return send_file(
            archivo_temp,
            mimetype=mimetype,
            as_attachment=True,
            download_name=f'resultados_comunidades_influencers.{formato}'
        )
    
    except Exception as e:
        return jsonify({'estado': 'error', 'mensaje': f'Error al exportar datos: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True)