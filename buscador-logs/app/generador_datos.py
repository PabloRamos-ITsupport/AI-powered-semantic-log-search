import os
import random
import uuid
from datetime import datetime, timedelta, timezone

import psycopg
from sentence_transformers import SentenceTransformer


# Este script AÑADE registros. No borra ni modifica los que ya existen.
TOTAL_REGISTROS = 20000
LOTE = 100
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEMILLA = 20261110

CONNINFO = {
    "host": os.getenv("DB_HOST", "host.docker.internal"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "logsdb"),
    "user": os.getenv("DB_USER", "logsuser"),
    "password": os.getenv("DB_PASSWORD", "admin"),
}

rng = random.Random(SEMILLA)

IPS = [
    f"192.168.{rng.randint(0, 10)}.{rng.randint(2, 250)}"
    for _ in range(250)
]
IPS_EXTERNAS = [
    f"{rng.randint(11, 223)}.{rng.randint(0, 255)}."
    f"{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    for _ in range(250)
]
USUARIOS = [
    "alumno", "admin", "root", "soporte", "backup", "monitor",
    "deploy", "operador", "servicio_web", "analista", "invitado",
    "postgres", "maria", "tecnico", "app_user",
]
HOSTS = [
    "servidor-web-01", "servidor-web-02", "servidor-db-01",
    "servidor-db-02", "proxy-01", "proxy-02", "nodo-docker-01",
    "nodo-linux-01", "servidor-dns-01", "servidor-backup-01",
    "servidor-ficheros-01", "servidor-monitor-01",
]
APPS = ["portal", "api-clientes", "inventario", "autenticacion",
        "facturacion", "gestor-documental", "servicio-pedidos"]
ZONAS = ["interna.local", "empresa.test", "servicios.local",
         "sucursal.test", "laboratorio.local"]
ARCHIVOS = ["usuarios.csv", "facturas.db", "logs.tar.gz",
            "config.yml", "documentos.zip", "backup_full.sql"]
PROCESOS = ["worker", "scheduler", "nginx", "postgres", "redis-server",
            "python3", "sshd", "systemd"]


def elegir(lista):
    return rng.choice(lista)


def crear_evento(servicio):
    """Devuelve nivel, mensaje y host con contenido variable."""
    host = elegir(HOSTS)
    ip = elegir(IPS)
    ip_ext = elegir(IPS_EXTERNAS)
    usuario = elegir(USUARIOS)
    app = elegir(APPS)
    puerto = rng.randint(1024, 65535)

    if servicio == "sshd":
        casos = [
            ("INFO", f"Inicio de sesión SSH correcto para {usuario} desde {ip}, puerto {puerto}, autenticación por clave pública"),
            ("WARNING", f"Contraseña incorrecta para el usuario {usuario} desde {ip_ext}; intento {rng.randint(1, 12)}"),
            ("ERROR", f"Autenticación SSH rechazada para {usuario} desde {ip_ext}; método de acceso no permitido"),
            ("WARNING", f"Usuario inexistente {usuario} intentó acceder por SSH desde {ip_ext}"),
            ("INFO", f"Sesión SSH de {usuario} cerrada; duración {rng.randint(1, 240)} minutos"),
            ("CRITICAL", f"Bloqueada temporalmente la dirección {ip_ext} tras {rng.randint(5, 30)} intentos SSH fallidos"),
        ]
        host = elegir(["servidor-web-01", "servidor-web-02", "nodo-linux-01"])

    elif servicio == "nginx":
        casos = [
            ("ERROR", f"Respuesta HTTP 502 al solicitar /api/{app}; el servidor ascendente {elegir(HOSTS)} no respondió"),
            ("ERROR", f"Respuesta HTTP 504 por tiempo de espera de {rng.randint(5, 90)} segundos en /{app}/consulta"),
            ("WARNING", f"Petición HTTP 429 desde {ip_ext}; límite de {rng.randint(30, 300)} solicitudes por minuto superado"),
            ("WARNING", f"Certificado TLS próximo a caducar para {elegir(ZONAS)}; quedan {rng.randint(1, 20)} días"),
            ("INFO", f"Petición GET /{app}/estado completada con HTTP 200 en {rng.randint(4, 950)} ms"),
            ("ERROR", f"HTTP 404 al buscar el recurso /{app}/{rng.randint(1000, 99999)}"),
            ("CRITICAL", f"Servicio web sin procesos worker disponibles; conexiones pendientes: {rng.randint(50, 2000)}"),
        ]
        host = elegir(["servidor-web-01", "servidor-web-02", "proxy-01", "proxy-02"])

    elif servicio == "postgresql":
        casos = [
            ("ERROR", f"Conexión rechazada a la base de datos {app}; host cliente {ip}, puerto {puerto}"),
            ("WARNING", f"Se alcanzó el {rng.randint(80, 99)} por ciento del máximo de conexiones PostgreSQL"),
            ("ERROR", f"Consulta cancelada por superar el límite de {rng.randint(10, 120)} segundos; base de datos {app}"),
            ("WARNING", f"Bloqueo de escritura detectado en la tabla {elegir(['usuarios', 'pedidos', 'sesiones', 'facturas'])} durante {rng.randint(2, 90)} segundos"),
            ("INFO", f"Transacción confirmada en {app}; duración {rng.randint(1, 800)} ms"),
            ("INFO", f"Copia de seguridad de PostgreSQL finalizada; tamaño {rng.randint(10, 900)} MB"),
            ("CRITICAL", f"Base de datos {app} no acepta conexiones; estado del servicio: DOWN"),
        ]
        host = elegir(["servidor-db-01", "servidor-db-02"])

    elif servicio == "mysql":
        casos = [
            ("ERROR", f"MySQL no puede abrir la base de datos {app}; permiso denegado para {usuario}"),
            ("WARNING", f"Consulta lenta en MySQL: {rng.randint(2, 60)} segundos en la tabla {elegir(['clientes', 'ventas', 'pedidos', 'productos'])}"),
            ("ERROR", f"Se perdió la conexión con MySQL durante una operación desde {ip}"),
            ("INFO", f"Actualización de {rng.randint(1, 5000)} filas completada en {app}"),
            ("CRITICAL", f"El proceso mysqld terminó inesperadamente; código de salida {rng.randint(1, 255)}"),
        ]
        host = elegir(["servidor-db-01", "servidor-db-02"])

    elif servicio == "redis":
        casos = [
            ("WARNING", f"Memoria Redis al {rng.randint(80, 99)} por ciento; uso actual {rng.randint(2, 30)} GB"),
            ("ERROR", f"Timeout al consultar la clave {uuid.UUID(int=rng.getrandbits(128)).hex[:12]} en Redis"),
            ("INFO", f"Persistencia RDB completada; {rng.randint(100, 500000)} claves guardadas"),
            ("ERROR", f"Cliente {app} perdió la conexión con Redis en {ip}:{rng.randint(6300, 6399)}"),
            ("CRITICAL", "Redis alcanzó el límite de memoria y comenzó a rechazar nuevas escrituras"),
        ]
        host = elegir(["servidor-web-01", "servidor-db-01", "nodo-docker-01"])

    elif servicio == "docker":
        casos = [
            ("ERROR", f"El contenedor {app}-{rng.randint(1, 20)} terminó con código {rng.randint(1, 255)}"),
            ("WARNING", f"El contenedor {app}-{rng.randint(1, 20)} superó el límite de memoria: {rng.randint(80, 99)} por ciento"),
            ("INFO", f"Imagen {app}:{rng.randint(1, 5)}.{rng.randint(0, 20)} descargada correctamente"),
            ("ERROR", f"No se pudo resolver el nombre DNS del servicio {app} dentro de la red del contenedor"),
            ("INFO", f"Contenedor {app}-{rng.randint(1, 20)} reiniciado por política de recuperación"),
        ]
        host = "nodo-docker-01"

    elif servicio == "kernel":
        casos = [
            ("WARNING", f"Uso elevado de CPU en {host}: {rng.randint(85, 100)} por ciento durante {rng.randint(1, 30)} minutos"),
            ("ERROR", f"El kernel detectó un proceso bloqueado: {elegir(PROCESOS)} con PID {rng.randint(100, 30000)}"),
            ("CRITICAL", f"OOM Killer finalizó el proceso {elegir(PROCESOS)} por falta de memoria; PID {rng.randint(100, 30000)}"),
            ("WARNING", f"Temperatura del procesador alcanzó {rng.randint(75, 105)} grados Celsius"),
            ("INFO", f"Interfaz de red {elegir(['eth0', 'ens33', 'wlan0'])} activada correctamente"),
        ]

    elif servicio == "systemd":
        casos = [
            ("ERROR", f"El servicio {elegir(PROCESOS)}.service falló al arrancar; código {rng.randint(1, 255)}"),
            ("WARNING", f"Reinicio automático del servicio {app} tras {rng.randint(2, 8)} fallos consecutivos"),
            ("INFO", f"Servicio {app}.service iniciado correctamente en {rng.randint(1, 9000)} ms"),
            ("CRITICAL", f"Unidad {app}.service entró en estado failed y no pudo recuperarse"),
        ]

    elif servicio == "dns":
        casos = [
            ("ERROR", f"Falló la resolución DNS de {app}.{elegir(ZONAS)} desde el servidor {host}"),
            ("WARNING", f"Respuesta DNS lenta para {elegir(ZONAS)}: {rng.randint(500, 8000)} ms"),
            ("ERROR", f"Servidor DNS {ip} no responde a consultas UDP en el puerto 53"),
            ("INFO", f"Registro A actualizado para {app}.{elegir(ZONAS)} con dirección {ip}"),
            ("CRITICAL", f"No hay servidores DNS alternativos disponibles para resolver {elegir(ZONAS)}"),
        ]
        host = "servidor-dns-01"

    elif servicio == "firewall":
        casos = [
            ("WARNING", f"Firewall bloqueó una conexión entrante desde {ip_ext} al puerto {rng.choice([22, 23, 3389, 5432, 8080])}"),
            ("ERROR", f"Conexión saliente denegada para {app} hacia {ip_ext}:{puerto} por política de seguridad"),
            ("INFO", f"Regla de firewall actualizada por {usuario}; identificador {rng.randint(100, 9999)}"),
            ("CRITICAL", f"Detectado escaneo de puertos desde {ip_ext}; {rng.randint(10, 500)} puertos examinados"),
        ]

    elif servicio == "backup":
        casos = [
            ("ERROR", f"Falló la copia de seguridad de {elegir(ARCHIVOS)}; espacio insuficiente en el destino"),
            ("INFO", f"Backup incremental de {app} completado; {rng.randint(10, 8000)} MB transferidos"),
            ("WARNING", f"La última copia de {app} tiene {rng.randint(25, 100)} horas y supera el intervalo recomendado"),
            ("ERROR", f"No se pudo verificar la integridad del archivo {elegir(ARCHIVOS)}; checksum diferente"),
            ("INFO", f"Restauración de {elegir(ARCHIVOS)} finalizada en {rng.randint(5, 900)} segundos"),
        ]
        host = "servidor-backup-01"

    elif servicio == "aplicacion":
        casos = [
            ("ERROR", f"Excepción {elegir(['ValueError', 'ConnectionError', 'KeyError', 'RuntimeError', 'TimeoutError'])} en {app}; operación {elegir(['alta', 'consulta', 'borrado', 'actualización'])} cancelada"),
            ("WARNING", f"La aplicación {app} respondió en {rng.randint(2, 20)} segundos; umbral máximo: 2 segundos"),
            ("INFO", f"Proceso {elegir(['alta de usuario', 'generación de informe', 'envío de notificación', 'cierre de pedido'])} completado en {app}"),
            ("CRITICAL", f"Aplicación {app} dejó de responder; se han acumulado {rng.randint(10, 1000)} solicitudes"),
            ("ERROR", f"Fallo al conectar con el servicio externo {elegir(['pasarela de pago', 'correo', 'firma digital', 'identidad'])} desde {app}"),
        ]
        host = elegir(["servidor-web-01", "servidor-web-02", "nodo-docker-01"])

    elif servicio == "almacenamiento":
        casos = [
            ("WARNING", f"El volumen {elegir(['/var', '/data', '/home', '/backup'])} está ocupado al {rng.randint(85, 99)} por ciento"),
            ("ERROR", f"Error de lectura en el dispositivo {elegir(['/dev/sda1', '/dev/sdb2', '/dev/nvme0n1'])}; bloque {rng.randint(1000, 999999)}"),
            ("CRITICAL", f"Espacio libre inferior a {rng.randint(1, 5)} GB en el volumen de datos"),
            ("INFO", f"Disco {elegir(['/dev/sda', '/dev/sdb', '/dev/nvme0n1'])} comprobado; estado SMART correcto"),
        ]
        host = "servidor-ficheros-01"

    elif servicio == "monitorizacion":
        casos = [
            ("WARNING", f"Memoria RAM de {host} al {rng.randint(85, 99)} por ciento; proceso principal {elegir(PROCESOS)}"),
            ("CRITICAL", f"Monitorización detecta que {elegir(PROCESOS)} no responde en {host} desde hace {rng.randint(2, 60)} minutos"),
            ("INFO", f"Comprobación de disponibilidad de {app} correcta; latencia {rng.randint(1, 500)} ms"),
            ("ERROR", f"No se pudo recoger la métrica {elegir(['cpu_usage', 'disk_io', 'memory_free', 'network_packets'])} de {host}"),
        ]
        host = "servidor-monitor-01"

    else:
        raise ValueError(f"Servicio no contemplado: {servicio}")

    nivel, mensaje = elegir(casos)
    # Los datos variables del propio mensaje aportan diversidad semántica.
    # El identificador único de cada fila lo asigna PostgreSQL (columna id).
    return nivel, mensaje, host


SERVICIOS = [
    "sshd", "nginx", "postgresql", "mysql", "redis", "docker",
    "kernel", "systemd", "dns", "firewall", "backup",
    "aplicacion", "almacenamiento", "monitorizacion",
]


def generar_registro(indice, ahora):
    servicio = elegir(SERVICIOS)
    nivel, mensaje, host = crear_evento(servicio)
    timestamp = ahora - timedelta(
        seconds=rng.randint(0, 90 * 24 * 60 * 60)
    )
    return (timestamp, host, servicio, nivel, mensaje)


def main():
    print(f"Preparando {TOTAL_REGISTROS} registros nuevos...")
    print("Los registros existentes no se borrarán ni modificarán.")

    modelo = SentenceTransformer(MODELO)
    ahora = datetime.now(timezone.utc)
    insertados = 0

    with psycopg.connect(**CONNINFO) as conn:
        with conn.cursor() as cur:
            for inicio in range(0, TOTAL_REGISTROS, LOTE):
                fin = min(inicio + LOTE, TOTAL_REGISTROS)
                registros = [
                    generar_registro(i, ahora)
                    for i in range(inicio, fin)
                ]

                mensajes = [registro[4] for registro in registros]
                embeddings = modelo.encode(
                    mensajes,
                    batch_size=32,
                    show_progress_bar=False,
                    normalize_embeddings=True,
                )

                datos = []
                for registro, embedding in zip(registros, embeddings):
                    timestamp, host, servicio, nivel, mensaje = registro
                    datos.append((
                        timestamp,
                        host,
                        servicio,
                        nivel,
                        mensaje,
                        str(embedding.tolist()),
                    ))

                cur.executemany(
                    """
                    INSERT INTO logs
                        (timestamp, host, service, level, message, embedding)
                    VALUES
                        (%s, %s, %s, %s, %s, %s::vector)
                    """,
                    datos,
                )

                insertados += len(datos)
                print(f"Insertados en esta ejecución: {insertados}/{TOTAL_REGISTROS}")

    print("Proceso terminado correctamente.")
    print(f"Registros añadidos: {insertados}")
    print("No se ha ejecutado DELETE, TRUNCATE ni DROP.")


if __name__ == "__main__":
    main()
