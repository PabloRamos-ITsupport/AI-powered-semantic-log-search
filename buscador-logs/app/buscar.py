
import os
import psycopg
from sentence_transformers import SentenceTransformer

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

conninfo = {
    "host": os.getenv("DB_HOST", "host.docker.internal"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "logsdb"),
    "user": os.getenv("DB_USER", "logsuser"),
    "password": os.getenv(
        "DB_PASSWORD",
        "admin"
    ),
}


def main():
    consulta = input("¿Qué tipo de log quieres buscar? ").strip()

    if not consulta:
        print("Debes introducir una consulta.")
        return

    print("Cargando modelo y convirtiendo la consulta en embedding...")
    modelo = SentenceTransformer(MODELO)
    vector = modelo.encode(consulta).tolist()

    with psycopg.connect(**conninfo) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    timestamp,
                    service,
                    level,
                    message,
                    embedding <=> %s::vector AS distancia
                FROM logs
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT 3;
                """,
                (str(vector), str(vector)),
            )

            resultados = cur.fetchall()

    print("\nResultados más similares:")
    print("-" * 70)

    for log_id, timestamp, service, level, message, distancia in resultados:
        print(f"ID: {log_id} | Servicio: {service} | Nivel: {level}")
        print(f"Fecha: {timestamp}")
        print(f"Mensaje: {message}")
        print(f"Distancia: {distancia:.4f}")
        print("-" * 70)


if __name__ == "__main__":
    main()
