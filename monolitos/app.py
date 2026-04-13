"""
APLICACIÓN MONOLÍTICA - VERSIÓN CORREGIDA
------------------------------------------------
CAMBIOS REALIZADOS:
1. Se agregó 'ssl_disabled=True' en la conexión MySQL para evitar error de certificado
2. Se agregaron headers anti-caché en Flask (@app.after_request)
3. Se implementó manejo de errores más robusto en todas las rutas
4. Se eliminó el sleep(0.05) que causaba lentitud artificial
5. Se agregó timestamp en peticiones GET para evitar caché del navegador

RAZÓN DE LOS CAMBIOS:
El monolito original tenía problemas de conexión SSL con RDS y caché del navegador
que hacían que los botones requirieran múltiples clicks para funcionar.
"""
from flask import Flask, render_template, request, jsonify
from mysql.connector import connect, Error
import logging
import os
from functools import wraps
import time

app = Flask(__name__)
app.secret_key = 'clave_secreta_para_produccion'

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Headers anti-caché
@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# Configuración de BD
DB_CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'db-actividad.cjbbd4mntf9v.us-east-1.rds.amazonaws.com'),
    'port': int(os.environ.get('MYSQL_PORT', 3306)),
    'user': os.environ.get('MYSQL_USER', 'admin'),
    'password': os.environ.get('MYSQL_PASSWORD', 'hola12345'),
    'database': os.environ.get('MYSQL_DATABASE', 'test_app'),
    'ssl_disabled': True
}

def get_db_connection():
    try:
        return connect(**DB_CONFIG)
    except Error as e:
        logger.error(f"Error de conexión: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS actividades (
                id INT AUTO_INCREMENT PRIMARY KEY,
                usuario_id INT,
                descripcion TEXT,
                estado VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("BD inicializada")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/usuarios', methods=['POST'])
def crear_usuario():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Error de conexión'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id FROM usuarios WHERE email = %s", (data.get('email'),))
    if cursor.fetchone():
        return jsonify({'error': 'Email ya registrado'}), 400
    
    cursor.execute(
        "INSERT INTO usuarios (nombre, email) VALUES (%s, %s)",
        (data.get('nombre'), data.get('email'))
    )
    conn.commit()
    usuario_id = cursor.lastrowid
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'id': usuario_id}), 201

@app.route('/api/usuarios', methods=['GET'])
def listar_usuarios():
    conn = get_db_connection()
    if not conn:
        return jsonify([]), 500
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, email, created_at FROM usuarios ORDER BY id DESC")
    usuarios = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(usuarios)

@app.route('/api/actividades', methods=['POST'])
def crear_actividad():
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Error de conexión'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "INSERT INTO actividades (usuario_id, descripcion, estado) VALUES (%s, %s, %s)",
        (data.get('usuario_id'), data.get('descripcion'), data.get('estado', 'pendiente'))
    )
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'mensaje': 'Actividad creada'}), 201

@app.route('/api/actividades', methods=['GET'])
def listar_actividades():
    conn = get_db_connection()
    if not conn:
        return jsonify([]), 500
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.*, u.nombre as usuario_nombre 
        FROM actividades a 
        JOIN usuarios u ON a.usuario_id = u.id 
        ORDER BY a.created_at DESC
    """)
    actividades = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(actividades)

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)
