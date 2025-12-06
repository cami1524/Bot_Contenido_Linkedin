# 🤖 Bot de LinkedIn - Generador Automático de Contenido

Bot que genera contenido personalizado para LinkedIn usando IA (Google Gemini), almacena métricas y analiza el rendimiento de las publicaciones.

## ✨ Funcionalidades

- 📝 **Generación de posts** - Crea contenido personalizado basado en tu contexto
- 🎯 **Temas personalizados** - Genera posts sobre temas específicos
- 🧠 **Memoria** - Mantiene coherencia entre posts (no repite temas)
- 📊 **Métricas** - Recolecta likes, comentarios y shares de LinkedIn
- 📈 **Análisis** - Identifica mejores días, horarios y formatos
- ⏰ **Automatización** - Programación diaria con Task Scheduler

## 🛠️ Stack Tecnológico

- **Python 3.13**
- **Google Gemini** - Generación de contenido con IA
- **PostgreSQL** - Almacenamiento de posts y métricas
- **Docker** - Contenedor para la base de datos
- **RapidAPI** - Obtención de métricas de LinkedIn

## 📁 Estructura del Proyecto
proyecto_linkedin_automatico/
├── bot/
│ ├── init.py
│ ├── analyzer.py # Motor de análisis de métricas
│ ├── db.py # Conexión a PostgreSQL
│ ├── generator.py # Generador de posts con Gemini
│ ├── metrics.py # Recolector de métricas de LinkedIn
│ └── runner.py # Ejecutor principal
├── migrations/
│ └── schema.sql # Esquema de la base de datos
├── posts/ # Posts generados (.md)
├── docker-compose.yml # Configuración de PostgreSQL
├── requirements.txt # Dependencias
└── README.md


## 🚀 Instalación

### 1. Clonar el repositorio
git clone https://github.com/tu-usuario/proyecto_linkedin_automatico.git
cd proyecto_linkedin_automatico### 2. Crear entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac### 3. Instalar dependencias
pip install -r requirements.txt### 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus API keys### 5. Levantar PostgreSQL con Docker
docker-compose up -d### 6. Crear tablas en la base de datos
docker exec bot_camila_db psql -U postgres -d contenido -f /schema.sql## 💻 Uso

### Generar un post (tema libre)
python -m bot.runner### Generar un post sobre un tema específico
python -m bot.runner --tema "SQL para principiantes"### Recolectar métricas de LinkedIn
python -m bot.metrics### Analizar rendimiento
python -m bot.analyzer## 📊 Ejemplo de Análisis


## 🔮 Roadmap

- [ ] Dashboard web con métricas
- [ ] Sugerencias de contenido basadas en tendencias
- [ ] A/B testing de posts

## 👩‍💻 Autor

**Camila** - [LinkedIn](https://www.linkedin.com/in/camila-cardenal-451808181/)
