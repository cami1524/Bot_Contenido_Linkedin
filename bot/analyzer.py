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


def get_metrics_history(post_id: str = None, limit: int = 5) -> dict:
    """Obtiene historial de métricas para gráfico de evolución."""
    conn = get_conn()
    cur = conn.cursor()
    
    # Obtener top posts con más historial
    cur.execute("""
        SELECT linkedin_post_id, 
               array_agg(recorded_at ORDER BY recorded_at) as dates,
               array_agg(likes ORDER BY recorded_at) as likes_hist
        FROM metrics_history
        GROUP BY linkedin_post_id
        HAVING COUNT(*) > 1
        ORDER BY MAX(likes) DESC
        LIMIT %s
    """, (limit,))
    
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    result = {}
    for row in rows:
        post_id = row[0][:8] + "..."  # Acortar ID
        dates = [d.strftime('%d/%m') for d in row[1]] if row[1] else []
        likes = list(row[2]) if row[2] else []
        result[post_id] = {'dates': dates, 'likes': likes}
    
    return result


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


def generate_html_report(metrics: list, output_path: str = "reports/dashboard.html"):
    """Genera un dashboard HTML con gráficos."""
    import os
    import json
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    by_day = analyze_by_day(metrics)
    by_hour = analyze_by_hour(metrics)
    by_length = analyze_post_length(metrics)
    top_posts = analyze_best_posts(metrics)
    recommendations = generate_recommendations(metrics)
    history = get_metrics_history(limit=3)
    
    # Datos para gráficos
    days_labels = list(by_day.keys())
    days_values = list(by_day.values())
    hours_labels = list(by_hour.keys())[:10]
    hours_values = list(by_hour.values())[:10]
    
    # Datos para gráfico de evolución
    history_datasets = []
    colors = ['#00d4ff', '#00ff88', '#ff6b6b']
    for i, (post_id, data) in enumerate(history.items()):
        history_datasets.append({
            'label': post_id,
            'data': data['likes'],
            'borderColor': colors[i % len(colors)],
            'tension': 0.3,
            'fill': False
        })
    history_labels = list(history.values())[0]['dates'] if history else []
    
    total_likes = sum(m['likes'] for m in metrics)
    total_comments = sum(m['comments'] for m in metrics)
    total_shares = sum(m['shares'] for m in metrics)
    avg_engagement = round(sum(
        m['likes'] + m['comments']*2 + m['shares']*3 for m in metrics
    ) / len(metrics), 1) if metrics else 0
    
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📊 Dashboard LinkedIn</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', sans-serif; background: #0a0a0f; color: #e0e0e0; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{ text-align: center; margin-bottom: 30px; color: #00d4ff; }}
        .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 30px; }}
        .kpi {{ background: linear-gradient(135deg, #1a1a2e, #16213e); padding: 25px; border-radius: 12px; text-align: center; border: 1px solid #00d4ff33; }}
        .kpi-value {{ font-size: 2.5em; font-weight: bold; color: #00d4ff; }}
        .kpi-label {{ color: #888; margin-top: 5px; }}
        .charts {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; margin-bottom: 30px; }}
        .chart-box {{ background: #1a1a2e; padding: 20px; border-radius: 12px; border: 1px solid #333; }}
        .chart-title {{ margin-bottom: 15px; color: #00d4ff; }}
        .top-posts {{ background: #1a1a2e; padding: 20px; border-radius: 12px; margin-bottom: 30px; border: 1px solid #333; }}
        .post {{ padding: 15px; border-bottom: 1px solid #333; }}
        .post:last-child {{ border-bottom: none; }}
        .post-text {{ color: #ccc; margin-bottom: 8px; }}
        .post-stats {{ color: #888; font-size: 0.9em; }}
        .post-engagement {{ color: #00d4ff; font-weight: bold; }}
        .recommendations {{ background: linear-gradient(135deg, #1a2a1a, #162e16); padding: 20px; border-radius: 12px; border: 1px solid #00ff8833; }}
        .rec {{ padding: 10px 0; border-bottom: 1px solid #333; }}
        .rec:last-child {{ border-bottom: none; }}
        .updated {{ text-align: center; color: #666; margin-top: 20px; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Dashboard de Performance - LinkedIn</h1>
        
        <div class="kpis">
            <div class="kpi">
                <div class="kpi-value">{len(metrics)}</div>
                <div class="kpi-label">Posts Analizados</div>
            </div>
            <div class="kpi">
                <div class="kpi-value">{total_likes}</div>
                <div class="kpi-label">Total Likes</div>
            </div>
            <div class="kpi">
                <div class="kpi-value">{total_comments}</div>
                <div class="kpi-label">Total Comentarios</div>
            </div>
            <div class="kpi">
                <div class="kpi-value">{avg_engagement}</div>
                <div class="kpi-label">Engagement Promedio</div>
            </div>
        </div>
        
        <div class="charts">
            <div class="chart-box">
                <h3 class="chart-title">📅 Engagement por Día</h3>
                <canvas id="chartDays"></canvas>
            </div>
            <div class="chart-box">
                <h3 class="chart-title">⏰ Mejores Horarios</h3>
                <canvas id="chartHours"></canvas>
            </div>
        </div>
        
        <div class="chart-box" style="margin-bottom: 30px;">
            <h3 class="chart-title">📈 Evolución de Likes (Top Posts)</h3>
            <canvas id="chartEvolution"></canvas>
            <p style="color: #666; font-size: 0.8em; margin-top: 10px;">* Se actualiza cada vez que se recolectan métricas</p>
        </div>
        
        <div class="top-posts">
            <h3 class="chart-title">🏆 Top 5 Posts</h3>
            {"".join(f'''
            <div class="post">
                <div class="post-text">{(p.get('post_text') or '')[:100]}...</div>
                <div class="post-stats">
                    <span class="post-engagement">[{p['engagement']} pts]</span>
                    👍 {p['likes']} | 💬 {p['comments']} | 🔄 {p['shares']}
                </div>
            </div>''' for p in top_posts)}
        </div>
        
        <div class="recommendations">
            <h3 class="chart-title">💡 Recomendaciones</h3>
            {"".join(f'<div class="rec">{r}</div>' for r in recommendations)}
        </div>
        
        <p class="updated">Actualizado: {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
    </div>
    
    <script>
        const chartConfig = {{
            type: 'bar',
            options: {{
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#888' }} }},
                    x: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#888' }} }}
                }}
            }}
        }};
        
        new Chart(document.getElementById('chartDays'), {{
            ...chartConfig,
            data: {{
                labels: {days_labels},
                datasets: [{{ data: {days_values}, backgroundColor: '#00d4ff88', borderColor: '#00d4ff', borderWidth: 1 }}]
            }}
        }});
        
        new Chart(document.getElementById('chartHours'), {{
            ...chartConfig,
            data: {{
                labels: {hours_labels},
                datasets: [{{ data: {hours_values}, backgroundColor: '#00ff8888', borderColor: '#00ff88', borderWidth: 1 }}]
            }}
        }});
        
        // Gráfico de evolución
        const historyData = {json.dumps(history_datasets)};
        if (historyData.length > 0) {{
            new Chart(document.getElementById('chartEvolution'), {{
                type: 'line',
                data: {{
                    labels: {json.dumps(history_labels)},
                    datasets: historyData
                }},
                options: {{
                    responsive: true,
                    plugins: {{ legend: {{ display: true, labels: {{ color: '#888' }} }} }},
                    scales: {{
                        y: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#888' }} }},
                        x: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#888' }} }}
                    }}
                }}
            }});
        }}
    </script>
</body>
</html>"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ Dashboard generado: {output_path}")
    return output_path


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
    
    # Generar HTML
    generate_html_report(metrics)


if __name__ == "__main__":
    run_analysis()