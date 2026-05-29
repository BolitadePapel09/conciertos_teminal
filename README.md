# 🎸 Sistema de Gestión de Conciertos
### Python + MySQL (XAMPP)

---

## 📋 Requisitos

- Python 3.8+
- XAMPP con MySQL corriendo
- pip

---

## 🚀 Instalación paso a paso

### 1. Instalar dependencia Python

```bash
pip install mysql-connector-python
```

### 2. Crear la base de datos

**Opción A — phpMyAdmin (recomendado con XAMPP):**
1. Abre el navegador → `http://localhost/phpmyadmin`
2. Clic en "SQL" (pestaña superior)
3. Pega el contenido de `setup.sql` y ejecuta

**Opción B — Línea de comandos:**
```bash
mysql -u root -p < setup.sql
```

### 3. Configurar conexión (si cambiaste la contraseña de MySQL)

Edita `conciertos.py`, busca `DB_CONFIG` al inicio y ajusta:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "TU_CONTRASEÑA",   # XAMPP por defecto está vacío
    "database": "conciertos_db",
}
```

### 4. Ejecutar el programa

```bash
python conciertos.py
```

---

## 🗂️ Estructura del proyecto

```
conciertos/
├── conciertos.py       ← Programa principal
├── setup.sql           ← Script para crear BD y datos de ejemplo
├── requirements.txt    ← Dependencias Python
├── README.md           ← Este archivo
├── backups/            ← Respaldos JSON (se crean automáticamente)
└── logs/
    └── historial.log   ← Registro de todas las operaciones
```

---

## 🗄️ Tablas de la base de datos

| Tabla        | Descripción                        |
|--------------|------------------------------------|
| `artistas`   | Nombre, género, país, email        |
| `venues`     | Lugar, ciudad, país, capacidad     |
| `conciertos` | Artista + Venue + fecha/hora/precio|

---

## ✨ Funcionalidades

| # | Función                          |
|---|----------------------------------|
| 1-4  | CRUD completo de Artistas     |
| 5-8  | CRUD completo de Venues       |
| 9-12 | CRUD completo de Conciertos   |
| 13 | Truncar tablas (con confirmación) |
| 14 | Ver historial de cambios (.log)   |
| 15 | Generar respaldo en JSON          |
| 16 | Restaurar BD desde archivo JSON   |

---

## 📝 Notas

- El programa crea la BD automáticamente si no existe.
- El pool de conexiones maneja 5 conexiones simultáneas.
- Los respaldos se guardan en `backups/backup_YYYYMMDD_HHMMSS.json`.
- El historial se guarda en `logs/historial.log`.
