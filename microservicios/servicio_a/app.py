"""
SERVICIO A - Servicio de Registro
"""
from flask import Flask, request, jsonify, render_template_string
import mysql.connector
import os
import requests
import logging
import time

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

SERVICIO_B_URL = os.environ.get('SERVICIO_B_URL', 'http://servicio_b:5001/procesar')

HTML_FORM = """
<!DOCTYPE html>
<html>
<head>
    <title>Servicio A - Registro</title>
    <style>
        body { font-family: Arial; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .container { max-width: 500px; margin: auto; background: white; padding: 20px; border-radius: 10px; }
        input, button { width: 100%; padding: 10px; margin: 10px 0; }
        button { background: #667eea; color: white; border: none; cursor: pointer; }
        .error { color: red; }
        .success { color: green; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📝 Servicio A - Registro de Usuarios</h1>
        <form id="registroForm">
            <input type="text" id="nombre" placeholder="Nombre completo" required>
            <input type="email" id="email" placeholder="Correo electrónico" required>
            <button type="submit">Registrar</button>
        </form>
        <div id="mensaje"></div>
    </div>
    <script>
        document.getElementById('registroForm').onsubmit = async (e) => {
            e.preventDefault();
            const nombre = document.getElementById('nombre').value;
            const email = document.getElementById('email').value;
            
            const response = await fetch('/registrar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nombre, email})
            });
            const result = await response.json();
            const div = document.getElementById('mensaje');
            if(result.success) {
                div.innerHTML = `<div class="success">✅ ${result.mensaje}</div>`;
                document.getElementById('registroForm').reset();
            } else {
                div.innerHTML = `<div class="error">❌ ${result.mensaje}</div>`;
            }
        };
    </script>
</body>
</html>
"""

def get_db_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Exception as e:
        logging.error(f"Error BD: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS registros (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        logging.info("✅ Tabla 'registros' lista")
    else:
        logging.error("❌ No se pudo conectar a BD")

@app.route('/')
def index():
    return render_template_string(HTML_FORM)

@app.route('/registrar', methods=['POST'])
def registrar():
    data = request.json
    nombre = data.get('nombre')
    email = data.get('email')
    
    if not nombre or not email:
        return jsonify({'success': False, 'mensaje': 'Nombre y email requeridos'}), 400
    
    # Guardar en BD
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'mensaje': 'Error de conexión a BD'}), 500
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM registros WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({'success': False, 'mensaje': 'Email ya registrado'}), 400
        
        cursor.execute("INSERT INTO registros (nombre, email) VALUES (%s, %s)", (nombre, email))
        conn.commit()
        registro_id = cursor.lastrowid
        logging.info(f"Registro guardado ID: {registro_id}")
    except Exception as e:
        logging.error(f"Error: {e}")
        return jsonify({'success': False, 'mensaje': f'Error: {str(e)}'}), 500
    finally:
        cursor.close()
        conn.close()
    
    # Intentar notificar al Servicio B con timeout más largo (5 segundos)
    notificacion_enviada = False
    try:
        logging.info(f"Intentando conectar a {SERVICIO_B_URL}")
        # Timeout aumentado a 5 segundos para permitir que B procese
        response = requests.post(
            SERVICIO_B_URL,
            json={'registro_id': registro_id, 'nombre': nombre, 'email': email},
            timeout=5  # Aumentado de 2 a 5 segundos
        )
        if response.status_code == 200:
            notificacion_enviada = True
            logging.info(f"✅ Notificación enviada a Servicio B")
        else:
            logging.warning(f"Respuesta inesperada: {response.status_code}")
    except requests.exceptions.Timeout:
        logging.warning("Timeout al conectar con Servicio B")
    except requests.exceptions.ConnectionError as e:
        logging.warning(f"Error de conexión: {e}")
    except Exception as e:
        logging.warning(f"Error: {e}")
    
    if notificacion_enviada:
        mensaje = "Registro guardado. Notificación enviada al Servicio B para procesamiento."
    else:
        mensaje = "Registro guardado. Servicio B en mantenimiento - se procesará más tarde."
    
    return jsonify({'success': True, 'mensaje': mensaje})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'servicio': 'A'})

if __name__ == '__main__':
    logging.info("=== INICIANDO SERVICIO A ===")
    logging.info(f"DB Host: {DB_CONFIG['host']}")
    logging.info(f"Servicio B URL: {SERVICIO_B_URL}")
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
