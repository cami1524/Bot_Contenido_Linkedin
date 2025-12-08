"""Recolector de métricas de LinkedIn."""
import os
from datetime import datetime

import requests
from dotenv import load_dotenv

from bot.db import get_conn

load_dotenv()

API_URL = "https://fresh-linkedin-scraper-api.p.rapidapi.com/api/v1/user/posts"
API_KEY = os.getenv("RAPIDAPI_KEY")
LINKEDIN_USERNAME = "camila-cardenal-451808181"  # Cambiá por tu username


def fetch_linkedin_posts(page: int = 1) -> list:
    """Obtiene posts de LinkedIn via API."""
    headers = {"x-rapidapi-key": API_KEY}
    params = {"page": page, "username": LINKEDIN_USERNAME}
    response = requests.get(API_URL, headers=headers, params=params)
    data = response.json()
    return data.get("data", [])


def save_metrics(posts: list):
    """Guarda métricas en la DB."""
    conn = get_conn()
    cur = conn.cursor()

    for post in posts:
        activity = post.get("activity", {})
        cur.execute("""
            INSERT INTO metrics 
            (linkedin_post_id, post_text, likes, comments, shares, created_at_linkedin)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (linkedin_post_id) 
            DO UPDATE SET 
                likes = EXCLUDED.likes,
                comments = EXCLUDED.comments,
                shares = EXCLUDED.shares,
                fetched_at = NOW()
        """, (
            post.get("id"),
            post.get("text", "")[:500],
            activity.get("num_likes", 0),
            activity.get("num_comments", 0),
            activity.get("num_shares", 0),
            post.get("created_at")
        ))

    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {len(posts)} posts guardados/actualizados")


def run_metrics():
    """Ejecuta el recolector de métricas."""
    print("Obteniendo posts de LinkedIn...")
    posts = fetch_linkedin_posts()
    print(f"Encontrados: {len(posts)} posts")
    save_metrics(posts)


if __name__ == "__main__":
    run_metrics()
