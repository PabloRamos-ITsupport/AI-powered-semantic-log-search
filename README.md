## 🔎 Buscador Semántico de Logs

Buscador semántico de registros de sistemas basado en inteligencia artificial, desarrollado con Python, Streamlit y PostgreSQL. Permite encontrar logs relacionados con una consulta en lenguaje natural, aunque no utilicen exactamente las mismas palabras.

## 📌 Descripción del proyecto

Este proyecto consiste en desarrollar una herramienta que facilita la búsqueda y localización de incidencias dentro de grandes cantidades de logs.

A diferencia de los buscadores tradicionales basados en palabras clave, utiliza embeddings para representar los mensajes mediante vectores numéricos y encontrar registros según su similitud semántica.

El sistema utiliza PostgreSQL junto con la extensión pgvector para almacenar y realizar búsquedas vectoriales de forma eficiente.

## 🚀 Características principales

- **Búsqueda semántica:** permite buscar logs utilizando lenguaje natural.
- **Inteligencia artificial:** utiliza Sentence Transformers para generar embeddings.
- **Búsqueda vectorial:** compara los vectores mediante distancia coseno.
- **Optimización:** utiliza índices HNSW para acelerar las búsquedas.
- **Eliminación de duplicados:** agrupa mensajes similares para evitar resultados repetidos.
- **Filtro SSH y root:** permite realizar búsquedas específicas relacionadas con intentos de acceso.
- **Interfaz web:** desarrollada con Streamlit.
- **Medición de rendimiento:** incluye un script para medir los tiempos de generación de embeddings y consultas a PostgreSQL.

## 🛠️ Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| Python | Lenguaje principal |
| Streamlit | Interfaz web |
| Sentence Transformers | Generación de embeddings |
| MiniLM-L12-v2 | Modelo de embeddings multilingüe |
| PostgreSQL | Base de datos |
| pgvector | Almacenamiento y búsqueda vectorial |
| HNSW | Índice para acelerar búsquedas |
| Docker | Contenedorización del entorno |

## 🧠 Modelo de inteligencia artificial

Se utiliza el modelo:

`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`

Este modelo transforma los textos en vectores de **384 dimensiones**, permitiendo comparar semánticamente las consultas del usuario con los mensajes almacenados.

Los embeddings se generan utilizando normalización para facilitar las comparaciones mediante distancia coseno.

## ⚙️ Funcionamiento

El funcionamiento general del sistema es el siguiente:

1. El usuario introduce una consulta en la interfaz web.
2. Sentence Transformers transforma la consulta en un embedding.
3. Python establece una conexión con PostgreSQL.
4. pgvector compara el embedding de la consulta con los embeddings almacenados.
5. PostgreSQL devuelve los logs más similares.
6. Se eliminan los resultados duplicados.
7. Streamlit muestra los resultados al usuario.

## 📊 Optimización del rendimiento

Se ha implementado un índice HNSW para mejorar la velocidad de las búsquedas vectoriales.

Configuración utilizada:

```sql
CREATE INDEX logs_embedding_hnsw
ON logs
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

También se han realizado pruebas con `EXPLAIN ANALYZE` para analizar los planes de ejecución de PostgreSQL y comprobar el uso del índice.

En una de las pruebas realizadas, el tiempo de ejecución pasó de **12,264 ms a 0,741 ms**, aproximadamente 16,5 veces más rápido.

Los resultados corresponden a las condiciones concretas de esa prueba y pueden variar según el equipo y los datos.

## 📁 Archivos principales

| Archivo | Descripción |
|---|---|
| `web.py` | Aplicación web y buscador semántico |
| `probar_embeddings.py` | Prueba de generación de embeddings |
| `medir_rendimiento.py` | Medición del rendimiento de las búsquedas |

## 💻 Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone URL_DEL_REPOSITORIO
cd buscador-logs
```

### 2. Instalar las dependencias

```bash
pip install streamlit psycopg sentence-transformers
```

También es necesario disponer de PostgreSQL con la extensión pgvector instalada.

### 3. Configurar la conexión con PostgreSQL

La aplicación permite configurar la conexión mediante variables de entorno:

| Variable | Valor predeterminado |
|---|---|
| `DB_HOST` | `host.docker.internal` |
| `DB_PORT` | `5432` |
| `DB_NAME` | `logsdb` |
| `DB_USER` | `logsuser` |
| `DB_PASSWORD` | `admin` |

Se recomienda configurar las credenciales mediante variables de entorno y no utilizar contraseñas predeterminadas en entornos reales.

### 4. Ejecutar la aplicación

```bash
streamlit run web.py
```

La aplicación estará disponible normalmente en:

`http://localhost:8501`

**Nota:** La base de datos debe estar previamente configurada, contener la tabla `logs` y disponer de embeddings generados con el mismo modelo utilizado por la aplicación.

## 📈 Pruebas de rendimiento

Para ejecutar las pruebas de rendimiento:

```bash
python medir_rendimiento.py
```

El script realiza cinco consultas de prueba y mide:

- Tiempo de generación del embedding.
- Tiempo de consulta a PostgreSQL.
- Tiempo total de cada búsqueda.

## 🔮 Posibles mejoras futuras

- Incorporar filtros por fechas, servicios y niveles de gravedad.
- Añadir autenticación y gestión de usuarios.
- Implementar alertas automáticas ante incidencias.
- Detectar patrones de errores repetidos.
- Incorporar análisis inteligente y recomendaciones de posibles soluciones.
- Mejorar la visualización y estadísticas de los logs.

## 👨‍💻 Autor

Proyecto desarrollado como trabajo académico.

---

**Tecnologías principales:** Python · Streamlit · PostgreSQL · pgvector · Sentence Transformers · Docker
