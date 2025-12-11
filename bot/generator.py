import os

from dotenv import load_dotenv
from google import genai

from bot.db import get_posts

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-2.5-flash"


def llamar_gemini(prompt: str) -> str:
    """Llama a Gemini y retorna la respuesta."""
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )
    return response.text


def obtener_memoria(limit: int = 3) -> str:
    """Obtiene los últimos posts para dar contexto de continuidad."""
    try:
        posts = get_posts(limit=limit)
        if not posts:
            return ""

        memoria = "\n--- POSTS ANTERIORES (para mantener coherencia) ---\n"
        for i, post in enumerate(posts, 1):
            memoria += f"\nPost {i}: {post['title']}\n"
        memoria += "\nNO repitas estos temas. Generá algo diferente pero relacionado.\n"
        return memoria
    except Exception:
        return ""


def generar_post(tema: str = None):
    """Genera un post. Si se pasa tema, genera sobre ese tema."""
    with open("contexto_ejemplo.md", "r", encoding="utf-8") as f:
        contexto = f.read()

    tema_texto = f"\nTema específico: {tema}" if tema else ""
    memoria = obtener_memoria()

    prompt = f"""
Usá este contexto personal:
{contexto}
{tema_texto}
{memoria}

Generá un post para LinkedIn con este formato:

# Título llamativo (con emoji al inicio)

Primer párrafo: gancho que atrape la atención (1-2 líneas).

Desarrollo: 2-3 párrafos cortos con el contenido principal.
- Podés usar bullets si aplica
- Usá emojis relevantes pero sin exagerar

Cierre: llamada a la acción o reflexión final.

Máximo 170 palabras. Separar bien los párrafos con líneas en blanco.
"""

    raw = llamar_gemini(prompt)

    # Limpiar markdown code blocks si Gemini los agrega
    texto = raw.strip()
    texto = texto.replace("```json", "").replace("```markdown", "")
    texto = texto.replace("```", "").strip()

    # Buscar título (primera línea que empiece con #)
    lineas = texto.split("\n")
    title = ""
    content_start = 0

    for i, linea in enumerate(lineas):
        if linea.strip().startswith("#"):
            title = linea.replace("#", "").strip()
            content_start = i + 1
            break

    # Si no encontró título, usar primera línea
    if not title and lineas:
        title = lineas[0].strip()
        content_start = 1

    content = "\n".join(lineas[content_start:]).strip()

    return {
        "title": title,
        "content": content,
        "raw": raw
    }
