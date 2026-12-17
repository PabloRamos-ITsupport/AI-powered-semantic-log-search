
from sentence_transformers import SentenceTransformer

print("Cargando modelo de embeddings...")

modelo = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

texto = "Fallos de autenticación SSH por contraseña incorrecta"

vector = modelo.encode(texto)

print("Modelo cargado correctamente.")
print(f"Dimensiones del vector: {len(vector)}")
print(f"Primeros cinco valores: {vector[:5]}")
