import argparse
import os
from datetime import datetime

from bot.db import init_db, save_post
from bot.generator import generar_post


def guardar_archivo(data: dict, tema: str = None) -> str:
    """Guarda el post en un archivo .md en la carpeta posts/."""
    os.makedirs("posts", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fecha_legible = datetime.now().strftime("%d/%m/%Y %H:%M")
    filename = f"posts/{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(f"📅 Fecha: {fecha_legible}\n")
        if tema:
            f.write(f"🏷️ Tema: {tema}\n")
        f.write("---\n\n")
        f.write(f"# {data['title']}\n\n")
        f.write(f"{data['content']}\n")
        f.write("\n---\n")
        f.write("*Generado automáticamente por Bot LinkedIn*\n")

    return filename


def run_once(tema: str = None):
    """Ejecuta el bot una vez. Opcionalmente con un tema específico."""
    print("Inicializando base...")
    init_db()

    if tema:
        print(f"Generando post sobre: {tema}")
    else:
        print("Generando post (tema libre)...")

    data = generar_post(tema=tema)

    print("Guardando en DB...")
    save_post(data["title"], data["content"], data["raw"])

    print("Guardando archivo...")
    filename = guardar_archivo(data, tema=tema)

    print(f"\n--- POST GENERADO ---")
    print(f"Archivo: {filename}")
    print(f"Título: {data['title']}")
    print(data["content"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot generador de posts")
    parser.add_argument(
        "--tema", "-t",
        type=str,
        default=None,
        help="Tema específico para el post"
    )
    args = parser.parse_args()
    run_once(tema=args.tema)
