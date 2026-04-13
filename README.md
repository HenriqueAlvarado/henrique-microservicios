# Proyecto: Sistema de Registro con Microservicios

**Alumno:** Henrique Alvarado
**Materia:** Diseño y Arquitectura de Software
**Fecha:** Abril 2026

---

## ¿Qué problema resuelve mi aplicación?

Mi aplicación resuelve el problema de registrar usuarios y procesar sus datos de forma asíncrona. Separa la captura de información (rápida) del procesamiento pesado (lento), permitiendo que el usuario reciba una respuesta inmediata mientras el sistema procesa en segundo plano.

---

## ¿Cuál era el problema del monolito?

Cuando ejecutaba Apache Benchmark contra el monolito, observaba que los tiempos de respuesta se disparaban drásticamente bajo carga. Por ejemplo, con 100 peticiones concurrentes, algunas tardaban más de 5 segundos. Esto ocurría porque el `time.sleep()` simulando procesamiento pesado bloqueaba toda la aplicación. Un usuario lento afectaba a todos los demás. En la terminal veía tiempos de respuesta inconsistentes y muchos requests fallando por timeout.

---

## ¿Qué responsabilidad tiene cada microservicio?

**Servicio A:** Recibe el registro del usuario a través de un formulario web, lo guarda inmediatamente en la tabla "registros" y notifica al Servicio B para procesamiento posterior.

**Servicio B:** Procesa la tarea pesada (simulada con time.sleep), guarda el resultado en la tabla "procesamientos" y no interactúa directamente con el usuario.

---

## ¿Cómo se comunican los servicios?

Los servicios se comunican vía HTTP REST. El Servicio A hace una petición POST a `http://servicio_b:5001/procesar`. Dentro de Docker, usar el nombre del contenedor como hostname funciona porque Docker Compose crea una red interna (bridge) donde los contenedores pueden resolverse por su nombre de servicio. No necesitan IPs fijas.

---

## Tablas en la base de datos

| Tabla | Servicio dueño | Qué guarda |
|-------|---------------|------------|
| registros | Servicio A | Datos del usuario (nombre, email) cuando se registra |
| procesamientos | Servicio B | Registro de procesamiento, tiempo que tomó y referencia al registro original |

---

## ¿Qué pasa si el Servicio B se cae?

Cuando el Servicio B está caído, el Servicio A sigue funcionando normalmente. Guarda el registro en su base de datos y responde al usuario con un mensaje: "Servicio B en mantenimiento - se procesará más tarde". Esto demuestra resiliencia: el sistema principal no falla porque un servicio secundario no esté disponible. En la evidencia se ve que el registro se guarda exitosamente aunque B esté en estado "exited".

---

## Cómo levantar el proyecto

```bash
# 1. Entrar a la carpeta de microservicios
cd ~/henrique-microservicios/microservicios

# 2. Las variables de entorno ya están configuradas en docker-compose.yml

# 3. Levantar los servicios
docker-compose up --build -d

# 4. Verificar que ambos corren
docker-compose ps

# 5. Abrir en el navegador
http://IP_DE_TU_EC2:5000
