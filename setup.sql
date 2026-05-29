-- ══════════════════════════════════════════════
--   SCRIPT SQL - SISTEMA DE CONCIERTOS
--   Ejecutar en phpMyAdmin o MySQL Workbench
-- ══════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS conciertos_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE conciertos_db;

-- ── TABLA: artistas ───────────────────────────
CREATE TABLE IF NOT EXISTS artistas (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    nombre    VARCHAR(150) NOT NULL,
    genero    VARCHAR(80)  NOT NULL,
    pais      VARCHAR(80)  NOT NULL,
    email     VARCHAR(150) UNIQUE,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ── TABLA: venues ─────────────────────────────
CREATE TABLE IF NOT EXISTS venues (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    nombre     VARCHAR(150) NOT NULL,
    ciudad     VARCHAR(100) NOT NULL,
    pais       VARCHAR(80)  NOT NULL,
    capacidad  INT          NOT NULL,
    creado_en  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ── TABLA: conciertos ─────────────────────────
CREATE TABLE IF NOT EXISTS conciertos (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    artista_id          INT            NOT NULL,
    venue_id            INT            NOT NULL,
    fecha               DATE           NOT NULL,
    hora                TIME           NOT NULL,
    precio              DECIMAL(10,2)  NOT NULL,
    boletos_disponibles INT            NOT NULL,
    estado              ENUM('programado','cancelado','realizado') DEFAULT 'programado',
    creado_en           DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (artista_id) REFERENCES artistas(id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id)   REFERENCES venues(id)   ON DELETE CASCADE
) ENGINE=InnoDB;

-- ── DATOS DE EJEMPLO ──────────────────────────
INSERT INTO artistas (nombre, genero, pais, email) VALUES
  ('Coldplay',         'Rock alternativo', 'Reino Unido', 'coldplay@example.com'),
  ('Bad Bunny',        'Reggaeton',        'Puerto Rico', 'badbunny@example.com'),
  ('Taylor Swift',     'Pop',              'Estados Unidos', 'tswift@example.com'),
  ('Café Tacvba',      'Rock en español',  'México',      'cafetacvba@example.com'),
  ('Rosalía',          'Flamenco-pop',     'España',      'rosalia@example.com');

INSERT INTO venues (nombre, ciudad, pais, capacidad) VALUES
  ('Foro Sol',            'Ciudad de México', 'México',          65000),
  ('Auditorio Nacional',  'Ciudad de México', 'México',          10000),
  ('Estadio Azteca',      'Ciudad de México', 'México',         105000),
  ('Arena CDMX',          'Ciudad de México', 'México',          22000),
  ('Palacio de los Deportes', 'Ciudad de México', 'México',      20000);

INSERT INTO conciertos (artista_id, venue_id, fecha, hora, precio, boletos_disponibles, estado) VALUES
  (1, 1, '2025-09-15', '20:00', 1500.00, 50000, 'programado'),
  (2, 3, '2025-10-01', '21:00', 2000.00, 80000, 'programado'),
  (3, 1, '2025-11-20', '19:30', 3500.00, 45000, 'programado'),
  (4, 2, '2025-08-10', '18:00',  800.00,  8000, 'realizado'),
  (5, 4, '2025-12-05', '20:30', 1200.00, 18000, 'programado');
