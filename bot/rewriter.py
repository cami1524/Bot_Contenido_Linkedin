# bot/rewriter.py
"""Reescritor de posts usando Gemini."""
import os

from dotenv import load_dotenv
from google import genai

from bot.db import get_conn

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-2.0-flash"


def reescribir(post_id: int, contenido: str) -> str:
    """Reescribe un post manteniendo el tono."""
    prompt = f"""
Sos editor. Reescribí este post manteniendo el tono cercano y técnico.
Hacelo más claro y accionable. Respondé solo el texto final.

Post original:
{contenido}
"""
    response = client.models.generate_content(model=MODEL, contents=prompt)
    nueva = response.text

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO versiones (post_id, version_num, contenido)
        VALUES (%s, %s, %s)
    """, (post_id, 2, nueva))
    conn.commit()
    cur.close()
    conn.close()
    return nueva
