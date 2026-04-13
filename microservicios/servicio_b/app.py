"""
SERVICIO B - Servicio de Tarea Pesada
"""
from flask import Flask, request, jsonify
import mysql.connector
import os
import time
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'db-actividad.cjbbd4mntf9v.us-east-1.rds.amazonaws.com'),
    'port': 3306,
    'user': os.environ.get('DB_USER', 'admin'),
    'password': os.environ.get('DB_PASSWORD', 'hola12345'),
    'database': os.environ.get('DB_NAME', 'microservicios_db'),
    'ssl_disabled': True
}

def get_db_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Exception as e:
        logging.error(f"Error BD: {e}")
        return None

def init_db():
    """Crear tabla procesamientos si no existe"""
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS procesamientos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                registro_id INT NOT NULL,
                nombre VARCHAR(100),
                email VARCHAR(100),
                procesado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                tiempo_procesamiento FLOAT
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        logging.info("✅ Tabla 'procesamientos' creada/verificada")
    else:
        logging.error("❌ No se pudo conectar a BD para crear tabla")

@app.route('/procesar', methods=['POST'])
def procesar():
    """Tarea pesada - simula procesamiento costoso"""
    data = request.json
    registro_id = data.get('registro_id')
    nombre = data.get('nombre')
    email = data.get('email')
    
    logging.info(f"Servicio B recibió petición para registro_id: {registro_id}")
    
    # SIMULACIÓN DE TAREA PESADA
    inicio = time.time()
    time.sleep(2)
    tiempo_total = time.time() - inicio
    
    # Guardar en tabla de procesamientos
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO procesamientos (registro_id, nombre, email, tiempo_procesamiento)
            VALUES (%s, %s, %s, %s)
        """, (registro_id, nombre, email, tiempo_total))
        conn.commit()
        cursor.close()
        conn.close()
        logging.info(f"Procesamiento guardado en BD")
    
    logging.info(f"Procesamiento completado en {tiempo_total:.2f} segundos")
    
    return jsonify({
        'success': True,
        'mensaje': 'Procesamiento completado',
        'tiempo_procesamiento': tiempo_total
    })

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'servicio': 'B'})

if __name__ == '__main__':
    logging.info("Iniciando Servicio B...")
    init_db()
    app.run(host='0.0.0.0', port=5001)
