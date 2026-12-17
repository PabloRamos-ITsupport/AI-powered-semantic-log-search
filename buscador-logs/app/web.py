
import os
import re

import psycopg
import streamlit as st
from sentence_transformers import SentenceTransformer


# =====================================================
# CONFIGURACIÓN
# =====================================================

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

CONNINFO = {
    "host": os.getenv("DB_HOST", "host.docker.internal"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "logsdb"),
    "user": os.getenv("DB_USER", "logsuser"),
    "password": os.getenv(
        "DB_PASSWORD",
        "admin"
    ),
}


st.set_page_config(
    page_title="Buscador semántico de logs",
    page_icon="🔎",
    layout="wide",
)


# =====================================================
# INTERFAZ
# =====================================================

st.title("🔎 Buscador semántico de logs")

st.write(
    "Busca registros de sistemas mediante consultas "
    "en lenguaje natural."
)


consulta = st.text_input(
    "¿Qué tipo de log quieres buscar?",
    placeholder="Ej.: errores de conexión con PostgreSQL",
)

cantidad = st.slider(
    "Número de resultados",
    min_value=1,
    max_value=50,
    value=10,
    step=1,
)


# =====================================================
# CARGAR MODELO
# =====================================================

@st.cache_resource
def cargar_modelo():

    return SentenceTransformer(MODELO)


modelo = cargar_modelo()


# =====================================================
# NORMALIZACIÓN DE MENSAJES
# =====================================================

def normalizar_mensaje(mensaje):

    mensaje = mensaje.lower().strip()

    # Eliminar únicamente el número del evento.
    mensaje = re.sub(
        r"evento de prueba\s+[0-9]+",
        "evento de prueba",
        mensaje,
        flags=re.IGNORECASE
    )

    # Normalizar espacios.
    mensaje = re.sub(
        r"\s+",
        " ",
        mensaje
    )

    return mensaje


# =====================================================
# DETECTAR BÚSQUEDAS ESPECÍFICAS
# =====================================================

def detectar_filtros(consulta):

    texto = consulta.casefold()

    busqueda_root_ssh = (
        "ssh" in texto and "root" in texto
    )

    return busqueda_root_ssh


# =====================================================
# BÚSQUEDA
# =====================================================

if st.button("Buscar", type="primary"):

    if not consulta.strip():

        st.warning(
            "Introduce una consulta para continuar."
        )

    else:

        with st.spinner("Buscando logs similares..."):

            try:

                # Crear embedding de la consulta.
                vector = modelo.encode(
                    consulta,
                    normalize_embeddings=True
                ).tolist()

                busqueda_root_ssh = detectar_filtros(
                    consulta
                )

                with psycopg.connect(**CONNINFO) as conn:

                    with conn.cursor() as cur:

                        cur.execute(
                            """
                            WITH candidatos AS (

                                SELECT
                                    id,
                                    timestamp,
                                    host,
                                    service,
                                    level,
                                    message,

                                    embedding <=> %s::vector
                                    AS distancia,

                                    regexp_replace(
                                        lower(trim(message)),
                                        'evento de prueba[[:space:]]+[0-9]+',
                                        'evento de prueba',
                                        'gi'
                                    ) AS mensaje_normalizado

                                FROM logs

                                WHERE
                                    embedding IS NOT NULL

                                    AND (
                                        NOT %s

                                        OR (
                                            service = 'sshd'

                                            AND (
                                                message ILIKE '%%root%%'

                                                OR message ILIKE
                                                '%%authentication failure%%'

                                                OR message ILIKE
                                                '%%invalid user%%'
                                            )
                                        )
                                    )
                            ),

                            resultados_ordenados AS (

                                SELECT
                                    *,

                                    ROW_NUMBER() OVER (

                                        PARTITION BY
                                            service,
                                            level,
                                            mensaje_normalizado

                                        ORDER BY
                                            distancia ASC,
                                            timestamp DESC

                                    ) AS repeticion

                                FROM candidatos
                            )

                            SELECT
                                id,
                                timestamp,
                                host,
                                service,
                                level,
                                message,
                                distancia

                            FROM resultados_ordenados

                            WHERE repeticion = 1

                            ORDER BY
                                distancia ASC

                            LIMIT %s;
                            """,

                            (
                                str(vector),
                                busqueda_root_ssh,
                                cantidad
                            )
                        )

                        resultados = cur.fetchall()

                # =====================================
                # MOSTRAR RESULTADOS
                # =====================================

                st.subheader("Resultados")

                st.caption(
                    f"Consulta: {consulta}"
                )

                if not resultados:

                    st.info(
                        "No se han encontrado logs relacionados."
                    )

                else:

                    st.success(
                        f"Se han encontrado {len(resultados)} "
                        "registros sin duplicados por número de evento."
                    )

                    for fila in resultados:

                        (
                            log_id,
                            timestamp,
                            host,
                            service,
                            level,
                            message,
                            distancia
                        ) = fila

                        with st.container(border=True):

                            st.markdown(
                                f"**Log #{log_id} · "
                                f"{service} · "
                                f"{level or 'Sin nivel'}**"
                            )

                            st.write(message)

                            st.caption(
                                f"Host: {host} · "
                                f"Fecha: {timestamp} · "
                                f"Distancia coseno: {distancia:.4f}"
                            )

            except psycopg.Error as error:

                st.error(
                    f"Error al consultar PostgreSQL: {error}"
                )

            except Exception as error:

                st.error(
                    f"Se ha producido un error: {error}"
                )
