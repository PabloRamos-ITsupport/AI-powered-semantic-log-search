
import os
import time

import psycopg
from sentence_transformers import SentenceTransformer


MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

CONNINFO = {
    "host": os.getenv("DB_HOST", "host.docker.internal"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "logsdb"),
    "user": os.getenv("DB_USER", "logsuser"),
    "password": os.getenv("DB_PASSWORD", "admin"),
}

CONSULTAS = [
    "Intentos de acceso no autorizado",
    "Problemas de conexión con la base de datos",
    "Errores al conectar con el servidor de aplicaciones",
    "Copias de seguridad completadas correctamente",
    "Conexiones SSH correctas",
]

print("Cargando modelo...")
inicio_modelo = time.perf_counter()
modelo = SentenceTransformer(MODELO)
tiempo_modelo = time.perf_counter() - inicio_modelo
print(f"Modelo cargado en {tiempo_modelo:.2f} segundos.")

with psycopg.connect(**CONNINFO) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM logs")
        total_logs = cur.fetchone()[0]

        print(f"\nTotal de logs: {total_logs}")
        print("\nResultados de las búsquedas:")
        print("-" * 60)

        for consulta in CONSULTAS:
            inicio_total = time.perf_counter()

            inicio_embedding = time.perf_counter()
            vector = modelo.encode(consulta, normalize_embeddings=True).tolist()
            tiempo_embedding = time.perf_counter() - inicio_embedding

            inicio_sql = time.perf_counter()
            cur.execute(
                """
                SELECT id, message
                FROM logs
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT 3
                """,
                (str(vector),),
            )
            resultados = cur.fetchall()
            tiempo_sql = time.perf_counter() - inicio_sql

            tiempo_total = time.perf_counter() - inicio_total

            print(f"\nConsulta: {consulta}")
            print(f"  Generación del embedding: {tiempo_embedding * 1000:.2f} ms")
            print(f"  Consulta a PostgreSQL:    {tiempo_sql * 1000:.2f} ms")
            print(f"  Tiempo total:             {tiempo_total * 1000:.2f} ms")
            print("  Primer resultado:")
            if resultados:
                print(f"    ID {resultados[0][0]}: {resultados[0][1]}")
            else:
                print("    No se encontraron resultados.")

print("\nMedición finalizada.")
