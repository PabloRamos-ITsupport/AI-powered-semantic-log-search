FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY probar_embeddings.py .
COPY buscar.py .
COPY web.py .
COPY generador_datos.py .
COPY medir_rendimiento.py .
COPY comparar_busquedas.py .

CMD ["python", "main.py"]
