
import os
import statistics
import time

import psycopg
from sentence_transformers import SentenceTransformer


MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REPETICIONES = 5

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


def buscar(cur, vector, modo):
    if modo == "exacta":
        cur.execute("SET LOCAL enable_indexscan = off")
        cur.execute("SET LOCAL enable_bitmapscan = off")
        cur.execute("SET LOCAL enable_seqscan = on")
    else:
        cur.execute("SET LOCAL enable_indexscan = on")
        cur.execute("SET LOCAL enable_bitmapscan = off")
        cur.execute("SET LOCAL enable_seqscan = off")
        cur.execute("SET LOCAL hnsw.ef_search = 100")

    inicio = time.perf_counter()

    cur.execute(
        """
        SELECT id
        FROM logs
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> %s::vector
        LIMIT 3
        """,
        (str(vector),),
    )

    resultados = [fila[0] for fila in cur.fetchall()]
    tiempo = (time.perf_counter() - inicio) * 1000

    return resultados, tiempo


print("Cargando modelo...")
modelo = SentenceTransformer(MODELO)

with psycopg.connect(**CONNINFO) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM logs")
        total = cur.fetchone()[0]

        print(f"\nTotal de registros: {total}")
        print(f"Repeticiones por búsqueda: {REPETICIONES}")

        tiempos_exactos = []
        tiempos_hnsw = []
        coincidencias = []

        for consulta in CONSULTAS:
            print("\n" + "=" * 60)
            print(f"CONSULTA: {consulta}")

            vector = modelo.encode(
                consulta,
                normalize_embeddings=True
            ).tolist()

            resultados_exactos = []
            resultados_hnsw = []

            tiempos_e = []
            tiempos_h = []

            # Calentamiento inicial, no incluido en las mediciones
            for modo in ["exacta", "hnsw"]:
                cur.execute("BEGIN")
                buscar(cur, vector, modo)
                conn.commit()

            # Mediciones repetidas
            for _ in range(REPETICIONES):
                cur.execute("BEGIN")
                ids, tiempo = buscar(cur, vector, "exacta")
                conn.commit()

                resultados_exactos = ids
                tiempos_e.append(tiempo)

                cur.execute("BEGIN")
                ids, tiempo = buscar(cur, vector, "hnsw")
                conn.commit()

                resultados_hnsw = ids
                tiempos_h.append(tiempo)

            mediana_e = statistics.median(tiempos_e)
            mediana_h = statistics.median(tiempos_h)

            coincidencia = len(
                set(resultados_exactos) & set(resultados_hnsw)
            ) / 3 * 100

            tiempos_exactos.append(mediana_e)
            tiempos_hnsw.append(mediana_h)
            coincidencias.append(coincidencia)

            print(f"Exacta - IDs: {resultados_exactos}")
            print(f"HNSW   - IDs: {resultados_hnsw}")
            print(f"Tiempo exacto (mediana): {mediana_e:.3f} ms")
            print(f"Tiempo HNSW (mediana):   {mediana_h:.3f} ms")
            print(f"Coincidencia Top 3:      {coincidencia:.1f}%")

        print("\n" + "=" * 60)
        print("RESUMEN GENERAL")

        media_exacta = statistics.mean(tiempos_exactos)
        media_hnsw = statistics.mean(tiempos_hnsw)
        media_coincidencia = statistics.mean(coincidencias)

        print(f"Media búsqueda exacta: {media_exacta:.3f} ms")
        print(f"Media búsqueda HNSW:   {media_hnsw:.3f} ms")
        print(f"Coincidencia media:    {media_coincidencia:.1f}%")

        if media_hnsw > 0:
            mejora = media_exacta / media_hnsw
            print(f"Relación de velocidad: {mejora:.2f}x")

print("\nComparación finalizada.")

