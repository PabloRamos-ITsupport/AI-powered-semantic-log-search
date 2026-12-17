
import os
import psycopg
from sentence_transformers import SentenceTransformer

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

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def main():
    print("Cargando modelo de embeddings...")

    modelo = SentenceTransformer(MODELO)

    with psycopg.connect(**conninfo) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, service, message
                FROM logs
                WHERE embedding IS NULL
                ORDER BY id;
            """)

            logs = cur.fetchall()

            if not logs:
                print("Todos los logs ya tienen embedding.")
                return

            print(f"Generando embeddings para {len(logs)} logs...")

            for log_id, service, message in logs:
                texto = f"Servicio: {service}. Mensaje: {message}"
                vector = modelo.encode(texto).tolist()

                cur.execute(
                    """
                    UPDATE logs
                    SET embedding = %s
                    WHERE id = %s;
                    """,
                    (str(vector), log_id),
                )

                print(f"Embedding guardado para el log ID {log_id}")

        conn.commit()

    print("Proceso completado correctamente.")


if __name__ == "__main__":
    main()
