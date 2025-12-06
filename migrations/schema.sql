-- posts
CREATE TABLE IF NOT EXISTS posts (
    id SERIAL PRIMARY KEY,
    fecha DATE DEFAULT CURRENT_DATE,
    idea TEXT,
    contenido TEXT,
    categoria TEXT,
    version INT DEFAULT 1,
    creado_en TIMESTAMP DEFAULT NOW()
);

-- reescrituras
CREATE TABLE IF NOT EXISTS versiones (
    id SERIAL PRIMARY KEY,
    post_id INT REFERENCES posts(id),
    version_num INT,
    contenido TEXT,
    creado_en TIMESTAMP DEFAULT NOW()
);

-- performance estimada
CREATE TABLE IF NOT EXISTS performance (
    id SERIAL PRIMARY KEY,
    post_id INT REFERENCES posts(id),
    calidad_estimada INT,
    engagement_estimado INT,
    claridad INT,
    creado_en TIMESTAMP DEFAULT NOW()
);

-- memoria a largo plazo
CREATE TABLE IF NOT EXISTS memoria (
    id SERIAL PRIMARY KEY,
    tipo TEXT,
    contenido TEXT,
    importancia INT DEFAULT 1,
    creado_en TIMESTAMP DEFAULT NOW()
);
