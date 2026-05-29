"""
╔══════════════════════════════════════════════════════════╗
║         SISTEMA DE GESTIÓN DE CONCIERTOS                 ║
║         Base de datos MySQL (XAMPP)                      ║
║         Pool de conexiones | CRUD | Historial | Backups  ║
╚══════════════════════════════════════════════════════════╝
"""

import mysql.connector
from mysql.connector import pooling, Error
import json
import os
import logging
import re
from datetime import datetime
from typing import Optional

# ─────────────────────────────────────────────
#  CONFIGURACIÓN
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",          # XAMPP por defecto no tiene contraseña
    "database": "conciertos_db",
    "charset": "utf8mb4",
}

POOL_CONFIG = {
    "pool_name": "conciertos_pool",
    "pool_size": 5,
    **DB_CONFIG,
}

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
LOG_DIR    = os.path.join(BASE_DIR, "logs")
LOG_FILE   = os.path.join(LOG_DIR, "historial.log")

os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(LOG_DIR,    exist_ok=True)

# ─────────────────────────────────────────────
#  LOGGER
# ─────────────────────────────────────────────
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)
logger = logging.getLogger("conciertos")

def log(accion: str, detalle: str = ""):
    msg = f"{accion}" + (f" → {detalle}" if detalle else "")
    logger.info(msg)
    print(f"  📝 Log: {msg}")

# ─────────────────────────────────────────────
#  POOL DE CONEXIONES
# ─────────────────────────────────────────────
_pool: Optional[pooling.MySQLConnectionPool] = None

def crear_base_de_datos():
    """Crea la BD si no existe (sin seleccionarla)."""
    cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    conn = mysql.connector.connect(**cfg)
    cur  = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    conn.commit()
    cur.close()
    conn.close()

def init_pool():
    global _pool
    crear_base_de_datos()
    _pool = pooling.MySQLConnectionPool(**POOL_CONFIG)
    print("  ✅ Pool de conexiones iniciado (tamaño: 5)")

def get_conn():
    if _pool is None:
        init_pool()
    return _pool.get_connection()

# ─────────────────────────────────────────────
#  CREACIÓN DE TABLAS
# ─────────────────────────────────────────────
DDL = """
CREATE TABLE IF NOT EXISTS artistas (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(150) NOT NULL,
    genero      VARCHAR(80)  NOT NULL,
    pais        VARCHAR(80)  NOT NULL,
    email       VARCHAR(150) UNIQUE,
    creado_en   DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS venues (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(150) NOT NULL,
    ciudad      VARCHAR(100) NOT NULL,
    pais        VARCHAR(80)  NOT NULL,
    capacidad   INT          NOT NULL,
    creado_en   DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS conciertos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    artista_id  INT          NOT NULL,
    venue_id    INT          NOT NULL,
    fecha       DATE         NOT NULL,
    hora        TIME         NOT NULL,
    precio      DECIMAL(10,2) NOT NULL,
    boletos_disponibles INT  NOT NULL,
    estado      ENUM('programado','cancelado','realizado') DEFAULT 'programado',
    creado_en   DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (artista_id) REFERENCES artistas(id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id)   REFERENCES venues(id)   ON DELETE CASCADE
) ENGINE=InnoDB;
"""

def crear_tablas():
    conn = get_conn()
    cur  = conn.cursor()
    for stmt in DDL.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            cur.execute(stmt)
    conn.commit()
    cur.close()
    conn.close()
    print("  ✅ Tablas verificadas/creadas.")

# ─────────────────────────────────────────────
#  VALIDACIONES
# ─────────────────────────────────────────────
def val_no_vacio(valor: str, campo: str) -> str:
    if not valor.strip():
        raise ValueError(f"'{campo}' no puede estar vacío.")
    return valor.strip()

def val_entero_positivo(valor: str, campo: str) -> int:
    try:
        n = int(valor)
        if n <= 0:
            raise ValueError()
        return n
    except ValueError:
        raise ValueError(f"'{campo}' debe ser un número entero positivo.")

def val_decimal_positivo(valor: str, campo: str) -> float:
    try:
        n = float(valor)
        if n < 0:
            raise ValueError()
        return n
    except ValueError:
        raise ValueError(f"'{campo}' debe ser un número decimal positivo.")

def val_fecha(valor: str) -> str:
    try:
        datetime.strptime(valor.strip(), "%Y-%m-%d")
        return valor.strip()
    except ValueError:
        raise ValueError("Fecha inválida. Use formato YYYY-MM-DD.")

def val_hora(valor: str) -> str:
    try:
        datetime.strptime(valor.strip(), "%H:%M")
        return valor.strip()
    except ValueError:
        raise ValueError("Hora inválida. Use formato HH:MM.")

def val_email(valor: str) -> str:
    valor = valor.strip()
    if valor and not re.match(r"[^@]+@[^@]+\.[^@]+", valor):
        raise ValueError("Email inválido.")
    return valor

def input_val(prompt: str, validador=None, opcional=False):
    while True:
        try:
            val = input(f"  {prompt}: ").strip()
            if opcional and val == "":
                return None
            if validador:
                return validador(val)
            return val_no_vacio(val, prompt)
        except ValueError as e:
            print(f"  ⚠️  {e}")

# ─────────────────────────────────────────────
#  HELPERS DE IMPRESIÓN
# ─────────────────────────────────────────────
def separador(ch="─", n=60):
    print(ch * n)

def encabezado(titulo: str):
    separador("═")
    print(f"  {titulo}")
    separador("═")

def tabla(cols, filas):
    anchos = [max(len(str(c)), max((len(str(f[i])) for f in filas), default=0))
              for i, c in enumerate(cols)]
    fmt = "  " + "  ".join(f"{{:<{a}}}" for a in anchos)
    separador()
    print(fmt.format(*cols))
    separador()
    for f in filas:
        print(fmt.format(*[str(x) for x in f]))
    separador()

# ─────────────────────────────────────────────
#  ══════════  ARTISTAS  ══════════
# ─────────────────────────────────────────────
def listar_artistas():
    encabezado("🎤 ARTISTAS REGISTRADOS")
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, nombre, genero, pais, email FROM artistas ORDER BY nombre")
    rows = cur.fetchall()
    cur.close(); conn.close()
    if not rows:
        print("  Sin registros.")
        return
    tabla(["ID","Nombre","Género","País","Email"], rows)

def agregar_artista():
    encabezado("🎤 AGREGAR ARTISTA")
    nombre = input_val("Nombre")
    genero = input_val("Género musical")
    pais   = input_val("País de origen")
    email  = input_val("Email (opcional)", val_email, opcional=True)
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO artistas (nombre, genero, pais, email) VALUES (%s,%s,%s,%s)",
                (nombre, genero, pais, email))
    conn.commit()
    nuevo_id = cur.lastrowid
    cur.close(); conn.close()
    log("INSERT artistas", f"id={nuevo_id} nombre='{nombre}'")
    print(f"  ✅ Artista '{nombre}' creado con ID {nuevo_id}.")

def actualizar_artista():
    encabezado("🎤 ACTUALIZAR ARTISTA")
    listar_artistas()
    aid = input_val("ID del artista a editar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT nombre, genero, pais, email FROM artistas WHERE id=%s", (aid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Artista no encontrado."); cur.close(); conn.close(); return
    print(f"  Actual → nombre='{row[0]}' | género='{row[1]}' | país='{row[2]}' | email='{row[3]}'")
    print("  (Presiona Enter para conservar el valor actual)")
    nombre = input(f"  Nombre [{row[0]}]: ").strip() or row[0]
    genero = input(f"  Género [{row[1]}]: ").strip() or row[1]
    pais   = input(f"  País   [{row[2]}]: ").strip() or row[2]
    email_raw = input(f"  Email  [{row[3]}]: ").strip()
    email  = val_email(email_raw) if email_raw else row[3]
    cur.execute("UPDATE artistas SET nombre=%s, genero=%s, pais=%s, email=%s WHERE id=%s",
                (nombre, genero, pais, email, aid))
    conn.commit(); cur.close(); conn.close()
    log("UPDATE artistas", f"id={aid}")
    print("  ✅ Artista actualizado.")

def eliminar_artista():
    encabezado("🎤 ELIMINAR ARTISTA")
    listar_artistas()
    aid = input_val("ID del artista a eliminar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT nombre FROM artistas WHERE id=%s", (aid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Artista no encontrado."); cur.close(); conn.close(); return
    confirm = input(f"  ¿Eliminar '{row[0]}'? (s/N): ").strip().lower()
    if confirm == "s":
        cur.execute("DELETE FROM artistas WHERE id=%s", (aid,))
        conn.commit()
        log("DELETE artistas", f"id={aid} nombre='{row[0]}'")
        print("  ✅ Artista eliminado.")
    else:
        print("  Operación cancelada.")
    cur.close(); conn.close()

# ─────────────────────────────────────────────
#  ══════════  VENUES  ══════════
# ─────────────────────────────────────────────
def listar_venues():
    encabezado("🏟️  VENUES REGISTRADOS")
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, nombre, ciudad, pais, capacidad FROM venues ORDER BY nombre")
    rows = cur.fetchall()
    cur.close(); conn.close()
    if not rows:
        print("  Sin registros."); return
    tabla(["ID","Nombre","Ciudad","País","Capacidad"], rows)

def agregar_venue():
    encabezado("🏟️  AGREGAR VENUE")
    nombre    = input_val("Nombre del venue")
    ciudad    = input_val("Ciudad")
    pais      = input_val("País")
    capacidad = input_val("Capacidad (personas)", lambda v: val_entero_positivo(v, "Capacidad"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO venues (nombre, ciudad, pais, capacidad) VALUES (%s,%s,%s,%s)",
                (nombre, ciudad, pais, capacidad))
    conn.commit()
    nuevo_id = cur.lastrowid
    cur.close(); conn.close()
    log("INSERT venues", f"id={nuevo_id} nombre='{nombre}'")
    print(f"  ✅ Venue '{nombre}' creado con ID {nuevo_id}.")

def actualizar_venue():
    encabezado("🏟️  ACTUALIZAR VENUE")
    listar_venues()
    vid = input_val("ID del venue a editar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT nombre, ciudad, pais, capacidad FROM venues WHERE id=%s", (vid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Venue no encontrado."); cur.close(); conn.close(); return
    print("  (Presiona Enter para conservar el valor actual)")
    nombre    = input(f"  Nombre    [{row[0]}]: ").strip() or row[0]
    ciudad    = input(f"  Ciudad    [{row[1]}]: ").strip() or row[1]
    pais      = input(f"  País      [{row[2]}]: ").strip() or row[2]
    cap_raw   = input(f"  Capacidad [{row[3]}]: ").strip()
    capacidad = val_entero_positivo(cap_raw, "Capacidad") if cap_raw else row[3]
    cur.execute("UPDATE venues SET nombre=%s, ciudad=%s, pais=%s, capacidad=%s WHERE id=%s",
                (nombre, ciudad, pais, capacidad, vid))
    conn.commit(); cur.close(); conn.close()
    log("UPDATE venues", f"id={vid}")
    print("  ✅ Venue actualizado.")

def eliminar_venue():
    encabezado("🏟️  ELIMINAR VENUE")
    listar_venues()
    vid = input_val("ID del venue a eliminar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT nombre FROM venues WHERE id=%s", (vid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Venue no encontrado."); cur.close(); conn.close(); return
    confirm = input(f"  ¿Eliminar '{row[0]}'? (s/N): ").strip().lower()
    if confirm == "s":
        cur.execute("DELETE FROM venues WHERE id=%s", (vid,))
        conn.commit()
        log("DELETE venues", f"id={vid} nombre='{row[0]}'")
        print("  ✅ Venue eliminado.")
    else:
        print("  Operación cancelada.")
    cur.close(); conn.close()

# ─────────────────────────────────────────────
#  ══════════  CONCIERTOS  ══════════
# ─────────────────────────────────────────────
def listar_conciertos():
    encabezado("🎵 CONCIERTOS REGISTRADOS")
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        SELECT c.id, a.nombre, v.nombre, c.fecha, c.hora,
               c.precio, c.boletos_disponibles, c.estado
        FROM conciertos c
        JOIN artistas a ON a.id = c.artista_id
        JOIN venues   v ON v.id = c.venue_id
        ORDER BY c.fecha DESC
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    if not rows:
        print("  Sin registros."); return
    tabla(["ID","Artista","Venue","Fecha","Hora","Precio","Boletos","Estado"], rows)

def agregar_concierto():
    encabezado("🎵 AGREGAR CONCIERTO")
    listar_artistas()
    artista_id = input_val("ID del artista", lambda v: val_entero_positivo(v, "ID artista"))
    listar_venues()
    venue_id   = input_val("ID del venue",   lambda v: val_entero_positivo(v, "ID venue"))
    fecha      = input_val("Fecha (YYYY-MM-DD)", val_fecha)
    hora       = input_val("Hora  (HH:MM)",      val_hora)
    precio     = input_val("Precio por boleto",  lambda v: val_decimal_positivo(v, "Precio"))
    boletos    = input_val("Boletos disponibles", lambda v: val_entero_positivo(v, "Boletos"))
    conn = get_conn(); cur = conn.cursor()
    # Validar FK
    cur.execute("SELECT id FROM artistas WHERE id=%s", (artista_id,))
    if not cur.fetchone():
        print("  ❌ Artista no existe."); cur.close(); conn.close(); return
    cur.execute("SELECT id FROM venues WHERE id=%s", (venue_id,))
    if not cur.fetchone():
        print("  ❌ Venue no existe."); cur.close(); conn.close(); return
    cur.execute("""INSERT INTO conciertos
                   (artista_id, venue_id, fecha, hora, precio, boletos_disponibles)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (artista_id, venue_id, fecha, hora, precio, boletos))
    conn.commit()
    nuevo_id = cur.lastrowid
    cur.close(); conn.close()
    log("INSERT conciertos", f"id={nuevo_id} artista={artista_id} venue={venue_id} fecha={fecha}")
    print(f"  ✅ Concierto creado con ID {nuevo_id}.")

def actualizar_concierto():
    encabezado("🎵 ACTUALIZAR CONCIERTO")
    listar_conciertos()
    cid = input_val("ID del concierto a editar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT artista_id, venue_id, fecha, hora, precio, boletos_disponibles, estado FROM conciertos WHERE id=%s", (cid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Concierto no encontrado."); cur.close(); conn.close(); return
    print("  (Presiona Enter para conservar el valor actual)")
    a_raw = input(f"  Artista ID [{row[0]}]: ").strip()
    v_raw = input(f"  Venue ID   [{row[1]}]: ").strip()
    f_raw = input(f"  Fecha      [{row[2]}]: ").strip()
    h_raw = input(f"  Hora       [{row[3]}]: ").strip()
    p_raw = input(f"  Precio     [{row[4]}]: ").strip()
    b_raw = input(f"  Boletos    [{row[5]}]: ").strip()
    print(f"  Estado actual: {row[6]}")
    e_raw = input("  Estado [programado/cancelado/realizado]: ").strip()
    artista_id = val_entero_positivo(a_raw, "Artista ID") if a_raw else row[0]
    venue_id   = val_entero_positivo(v_raw, "Venue ID")   if v_raw else row[1]
    fecha      = val_fecha(f_raw)    if f_raw else str(row[2])
    hora       = val_hora(h_raw)     if h_raw else str(row[3])
    precio     = val_decimal_positivo(p_raw, "Precio") if p_raw else float(row[4])
    boletos    = val_entero_positivo(b_raw, "Boletos")  if b_raw else row[5]
    estados_ok = {"programado", "cancelado", "realizado"}
    estado     = e_raw if e_raw in estados_ok else row[6]
    cur.execute("""UPDATE conciertos SET artista_id=%s, venue_id=%s, fecha=%s, hora=%s,
                   precio=%s, boletos_disponibles=%s, estado=%s WHERE id=%s""",
                (artista_id, venue_id, fecha, hora, precio, boletos, estado, cid))
    conn.commit(); cur.close(); conn.close()
    log("UPDATE conciertos", f"id={cid}")
    print("  ✅ Concierto actualizado.")

def eliminar_concierto():
    encabezado("🎵 ELIMINAR CONCIERTO")
    listar_conciertos()
    cid = input_val("ID del concierto a eliminar", lambda v: val_entero_positivo(v, "ID"))
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT fecha FROM conciertos WHERE id=%s", (cid,))
    row = cur.fetchone()
    if not row:
        print("  ❌ Concierto no encontrado."); cur.close(); conn.close(); return
    confirm = input(f"  ¿Eliminar concierto del {row[0]}? (s/N): ").strip().lower()
    if confirm == "s":
        cur.execute("DELETE FROM conciertos WHERE id=%s", (cid,))
        conn.commit()
        log("DELETE conciertos", f"id={cid} fecha='{row[0]}'")
        print("  ✅ Concierto eliminado.")
    else:
        print("  Operación cancelada.")
    cur.close(); conn.close()

# ─────────────────────────────────────────────
#  TRUNCAR TABLAS
# ─────────────────────────────────────────────
def truncar_tablas():
    encabezado("⚠️  TRUNCAR TABLAS")
    print("  ADVERTENCIA: Esta operación elimina TODOS los registros.")
    tablas_disp = {"1": "conciertos", "2": "artistas", "3": "venues", "4": "TODAS"}
    for k, v in tablas_disp.items():
        print(f"  {k}. {v}")
    op = input("  Selecciona tabla a truncar (o 0 para cancelar): ").strip()
    if op == "0":
        print("  Cancelado."); return
    if op not in tablas_disp:
        print("  ❌ Opción inválida."); return
    confirm = input(f"  ¿Confirmar truncar '{tablas_disp[op]}'? Escribe CONFIRMAR: ").strip()
    if confirm != "CONFIRMAR":
        print("  Cancelado."); return
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SET FOREIGN_KEY_CHECKS=0")
    if op == "4":
        for t in ["conciertos", "artistas", "venues"]:
            cur.execute(f"TRUNCATE TABLE {t}")
            log("TRUNCATE", t)
    else:
        t = tablas_disp[op]
        cur.execute(f"TRUNCATE TABLE {t}")
        log("TRUNCATE", t)
    cur.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit(); cur.close(); conn.close()
    print("  ✅ Tabla(s) truncada(s).")

# ─────────────────────────────────────────────
#  HISTORIAL
# ─────────────────────────────────────────────
def ver_historial():
    encabezado("📋 HISTORIAL DE CAMBIOS")
    if not os.path.exists(LOG_FILE):
        print("  Sin historial aún."); return
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        lineas = f.readlines()
    if not lineas:
        print("  Sin historial aún."); return
    print(f"  Mostrando últimas 30 entradas de {len(lineas)} totales:\n")
    for linea in lineas[-30:]:
        print(f"  {linea.rstrip()}")
    separador()

# ─────────────────────────────────────────────
#  BACKUP A JSON
# ─────────────────────────────────────────────
def exportar_json():
    encabezado("💾 GENERAR RESPALDO JSON")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    conn = get_conn(); cur = conn.cursor(dictionary=True)
    backup = {}
    for tabla_n in ["artistas", "venues", "conciertos"]:
        cur.execute(f"SELECT * FROM {tabla_n}")
        rows = cur.fetchall()
        # Convertir tipos no serializables
        for r in rows:
            for k, v in r.items():
                if hasattr(v, "isoformat"):
                    r[k] = v.isoformat()
        backup[tabla_n] = rows
        print(f"  📦 {tabla_n}: {len(rows)} registros")
    cur.close(); conn.close()
    backup["_meta"] = {"fecha": timestamp, "tablas": list(backup.keys())}
    archivo = os.path.join(BACKUP_DIR, f"backup_{timestamp}.json")
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(backup, f, ensure_ascii=False, indent=2)
    log("BACKUP JSON", archivo)
    print(f"\n  ✅ Respaldo guardado en: {archivo}")

# ─────────────────────────────────────────────
#  RESTAURAR DESDE JSON
# ─────────────────────────────────────────────
def restaurar_json():
    encabezado("♻️  RESTAURAR DESDE JSON")
    archivos = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".json")])
    if not archivos:
        print("  Sin archivos de respaldo."); return
    for i, a in enumerate(archivos, 1):
        print(f"  {i}. {a}")
    sel = input("  Selecciona número de archivo (o 0 para cancelar): ").strip()
    if sel == "0":
        print("  Cancelado."); return
    try:
        idx = int(sel) - 1
        archivo = os.path.join(BACKUP_DIR, archivos[idx])
    except (ValueError, IndexError):
        print("  ❌ Selección inválida."); return
    confirm = input("  ⚠️  Esto sobreescribirá los datos actuales. Escribe CONFIRMAR: ").strip()
    if confirm != "CONFIRMAR":
        print("  Cancelado."); return
    with open(archivo, "r", encoding="utf-8") as f:
        data = json.load(f)
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SET FOREIGN_KEY_CHECKS=0")
    # Restaurar artistas
    cur.execute("TRUNCATE TABLE conciertos")
    cur.execute("TRUNCATE TABLE artistas")
    cur.execute("TRUNCATE TABLE venues")
    for r in data.get("artistas", []):
        cur.execute("INSERT INTO artistas (id, nombre, genero, pais, email, creado_en) VALUES (%s,%s,%s,%s,%s,%s)",
                    (r["id"], r["nombre"], r["genero"], r["pais"], r.get("email"), r["creado_en"]))
    for r in data.get("venues", []):
        cur.execute("INSERT INTO venues (id, nombre, ciudad, pais, capacidad, creado_en) VALUES (%s,%s,%s,%s,%s,%s)",
                    (r["id"], r["nombre"], r["ciudad"], r["pais"], r["capacidad"], r["creado_en"]))
    for r in data.get("conciertos", []):
        cur.execute("""INSERT INTO conciertos
                       (id, artista_id, venue_id, fecha, hora, precio, boletos_disponibles, estado, creado_en)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (r["id"], r["artista_id"], r["venue_id"], r["fecha"], r["hora"],
                     r["precio"], r["boletos_disponibles"], r["estado"], r["creado_en"]))
    cur.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit(); cur.close(); conn.close()
    log("RESTORE JSON", archivo)
    print("  ✅ Restauración completada.")

# ─────────────────────────────────────────────
#  MENÚ PRINCIPAL
# ─────────────────────────────────────────────
MENU = """
╔══════════════════════════════════════════════════════════╗
║          🎸  SISTEMA DE CONCIERTOS  🎸                   ║
╠══════════════════════════════════════════════════════════╣
║  ARTISTAS                                                ║
║  1. Listar artistas       2. Agregar artista             ║
║  3. Actualizar artista    4. Eliminar artista            ║
╠══════════════════════════════════════════════════════════╣
║  VENUES                                                  ║
║  5. Listar venues         6. Agregar venue               ║
║  7. Actualizar venue      8. Eliminar venue              ║
╠══════════════════════════════════════════════════════════╣
║  CONCIERTOS                                              ║
║  9. Listar conciertos    10. Agregar concierto           ║
║ 11. Actualizar concierto 12. Eliminar concierto         ║
╠══════════════════════════════════════════════════════════╣
║  MANTENIMIENTO                                           ║
║ 13. Truncar tablas       14. Ver historial de cambios   ║
║ 15. Generar respaldo JSON 16. Restaurar desde JSON      ║
╠══════════════════════════════════════════════════════════╣
║  0. Salir                                                ║
╚══════════════════════════════════════════════════════════╝
"""

OPCIONES = {
    "1":  listar_artistas,
    "2":  agregar_artista,
    "3":  actualizar_artista,
    "4":  eliminar_artista,
    "5":  listar_venues,
    "6":  agregar_venue,
    "7":  actualizar_venue,
    "8":  eliminar_venue,
    "9":  listar_conciertos,
    "10": agregar_concierto,
    "11": actualizar_concierto,
    "12": eliminar_concierto,
    "13": truncar_tablas,
    "14": ver_historial,
    "15": exportar_json,
    "16": restaurar_json,
}

def main():
    print("\n  🔌 Conectando a MySQL (XAMPP)...")
    try:
        init_pool()
        crear_tablas()
        log("SISTEMA", "Inicio de sesión")
    except Error as e:
        print(f"\n  ❌ Error de conexión: {e}")
        print("  Verifica que XAMPP/MySQL esté corriendo.")
        return

    while True:
        print(MENU)
        op = input("  Elige una opción: ").strip()
        if op == "0":
            log("SISTEMA", "Cierre de sesión")
            print("\n  👋 ¡Hasta luego!\n")
            break
        if op in OPCIONES:
            print()
            try:
                OPCIONES[op]()
            except Error as e:
                print(f"\n  ❌ Error de base de datos: {e}")
                log("ERROR", str(e))
            except Exception as e:
                print(f"\n  ❌ Error inesperado: {e}")
        else:
            print("  ❌ Opción inválida.")
        input("\n  Presiona Enter para continuar...")

if __name__ == "__main__":
    main()
