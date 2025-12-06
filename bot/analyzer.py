"""Motor de análisis de performance de LinkedIn."""
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))
from datetime import datetime

from bot.db import get_conn


def get_all_metrics() -> list:
    """Obtiene todas las métricas de la DB."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT linkedin_post_id, post_text, likes, comments, shares, 
               created_at_linkedin, fetched_at
        FROM metrics
        ORDER BY created_at_linkedin DESC
    """)
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(zip(columns, row)) for row in rows]


def analyze_best_posts(metrics: list, top_n: int = 5) -> list:
    """Top posts por engagement (likes + comments*2 + shares*3)."""
    for m in metrics:
        m['engagement'] = m['likes'] + (m['comments'] * 2) + (m['shares'] * 3)
    
    sorted_posts = sorted(metrics, key=lambda x: x['engagement'], reverse=True)
    return sorted_posts[:top_n]


def analyze_by_day(metrics: list) -> dict:
    """Analiza engagement promedio por día de la semana."""
    days = {0: 'Lunes', 1: 'Martes', 2: 'Miércoles', 3: 'Jueves', 
            4: 'Viernes', 5: 'Sábado', 6: 'Domingo'}
    day_stats = {d: {'total': 0, 'count': 0} for d in days.values()}
    
    for m in metrics:
        if m['created_at_linkedin']:
            dt = m['created_at_linkedin']
            if isinstance(dt, str):
                dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
            day_name = days[dt.weekday()]
            engagement = m['likes'] + (m['comments'] * 2) + (m['shares'] * 3)
            day_stats[day_name]['total'] += engagement
            day_stats[day_name]['count'] += 1
    
    # Calcular promedio
    result = {}
    for day, stats in day_stats.items():
        if stats['count'] > 0:
            result[day] = round(stats['total'] / stats['count'], 1)
        else:
            result[day] = 0
    
    return dict(sorted(result.items(), key=lambda x: x[1], reverse=True))


def analyze_by_hour(metrics: list) -> dict:
    """Analiza engagement promedio por hora del día."""
    hour_stats = {h: {'total': 0, 'count': 0} for h in range(24)}
    
    for m in metrics:
        if m['created_at_linkedin']:
            dt = m['created_at_linkedin']
            if isinstance(dt, str):
                dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
            hour = dt.hour
            engagement = m['likes'] + (m['comments'] * 2) + (m['shares'] * 3)
            hour_stats[hour]['total'] += engagement
            hour_stats[hour]['count'] += 1
    
    result = {}
    for hour, stats in hour_stats.items():
        if stats['count'] > 0:
            result[f"{hour:02d}:00"] = round(stats['total'] / stats['count'], 1)
    
    return dict(sorted(result.items(), key=lambda x: x[1], reverse=True))


def analyze_post_length(metrics: list) -> dict:
    """Analiza engagement vs longitud del post."""
    length_buckets = {
        'Corto (<100 chars)': {'total': 0, 'count': 0},
        'Medio (100-500 chars)': {'total': 0, 'count': 0},
        'Largo (500-1000 chars)': {'total': 0, 'count': 0},
        'Muy largo (>1000 chars)': {'total': 0, 'count': 0}
    }
    
    for m in metrics:
        text = m.get('post_text', '') or ''
        length = len(text)
        engagement = m['likes'] + (m['comments'] * 2) + (m['shares'] * 3)
        
        if length < 100:
            bucket = 'Corto (<100 chars)'
        elif length < 500:
            bucket = 'Medio (100-500 chars)'
        elif length < 1000:
            bucket = 'Largo (500-1000 chars)'
        else:
            bucket = 'Muy largo (>1000 chars)'
        
        length_buckets[bucket]['total'] += engagement
        length_buckets[bucket]['count'] += 1
    
    result = {}
    for bucket, stats in length_buckets.items():
        if stats['count'] > 0:
            result[bucket] = {
                'avg_engagement': round(stats['total'] / stats['count'], 1),
                'posts': stats['count']
            }
    
    return result


def generate_recommendations(metrics: list) -> list:
    """Genera recomendaciones basadas en el análisis."""
    recommendations = []
    
    # Mejor día
    by_day = analyze_by_day(metrics)
    if by_day:
        best_day = list(by_day.keys())[0]
        best_day_score = list(by_day.values())[0]
        recommendations.append(
            f"📅 Mejor día: {best_day} (engagement promedio: {best_day_score})"
        )
    
    # Mejor hora
    by_hour = analyze_by_hour(metrics)
    if by_hour:
        best_hour = list(by_hour.keys())[0]
        best_hour_score = list(by_hour.values())[0]
        recommendations.append(
            f"⏰ Mejor hora: {best_hour} (engagement promedio: {best_hour_score})"
        )
    
    # Longitud óptima
    by_length = analyze_post_length(metrics)
    if by_length:
        best_length = max(by_length.items(), 
                         key=lambda x: x[1]['avg_engagement'])
        recommendations.append(
            f"📝 Longitud óptima: {best_length[0]} "
            f"(engagement: {best_length[1]['avg_engagement']})"
        )
    
    # Promedio general
    if metrics:
        total_engagement = sum(
            m['likes'] + m['comments']*2 + m['shares']*3 for m in metrics
        )
        avg = round(total_engagement / len(metrics), 1)
        recommendations.append(f"📊 Engagement promedio: {avg}")
    
    return recommendations


def run_analysis():
    """Ejecuta el análisis completo y muestra resultados."""
    print("=" * 50)
    print("🔍 ANÁLISIS DE PERFORMANCE - LINKEDIN")
    print("=" * 50)
    
    metrics = get_all_metrics()
    
    if not metrics:
        print("⚠️ No hay métricas en la DB. Ejecutá primero: python -m bot.metrics")
        return
    
    print(f"\n📈 Total de posts analizados: {len(metrics)}")
    
    # Top posts
    print("\n🏆 TOP 5 POSTS (por engagement):")
    print("-" * 40)
    top_posts = analyze_best_posts(metrics)
    for i, post in enumerate(top_posts, 1):
        text_preview = (post['post_text'] or '')[:50] + '...'
        print(f"{i}. [{post['engagement']} pts] {text_preview}")
        print(f"   👍 {post['likes']} | 💬 {post['comments']} | 🔄 {post['shares']}")
    
    # Por día
    print("\n📅 ENGAGEMENT POR DÍA:")
    print("-" * 40)
    by_day = analyze_by_day(metrics)
    for day, score in by_day.items():
        bar = "█" * int(score / 5) if score > 0 else ""
        print(f"{day:12} {score:6.1f} {bar}")
    
    # Por hora
    print("\n⏰ MEJORES HORARIOS:")
    print("-" * 40)
    by_hour = analyze_by_hour(metrics)
    top_hours = list(by_hour.items())[:5]
    for hour, score in top_hours:
        print(f"{hour}: {score}")
    
    # Longitud
    print("\n📝 ENGAGEMENT POR LONGITUD:")
    print("-" * 40)
    by_length = analyze_post_length(metrics)
    for length, stats in by_length.items():
        print(f"{length}: {stats['avg_engagement']} ({stats['posts']} posts)")
    
    # Recomendaciones
    print("\n" + "=" * 50)
    print("💡 RECOMENDACIONES")
    print("=" * 50)
    recommendations = generate_recommendations(metrics)
    for rec in recommendations:
        print(rec)
    
    print("\n" + "=" * 50)


if __name__ == "__main__":
    run_analysis()