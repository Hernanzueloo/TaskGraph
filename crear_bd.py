"""
Crea la base de datos sobre la que trabaja el agente definido en chatbot_restaurante.py.
"""

import sqlite3


conexion = sqlite3.connect("restaurante.db")    # Conexión (crea el archivo si no existe)
cursor = conexion.cursor()  # Cursor para ejecutar comandos SQL
    
#Tabla mesas (para la disponibilidad)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS mesas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        hora TEXT NOT NULL,
        capacidad INTEGER NOT NULL,
        reservada INTEGER DEFAULT 0
    )
""")
    
#Tabla reservas (contiene las reservas)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS reservas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE NOT NULL,
        nombre TEXT NOT NULL,
        fecha TEXT NOT NULL,
        hora TEXT NOT NULL,
        personas INTEGER NOT NULL
    )
""")
    
# Rellenamos las tablas si estuvieran vacías (pasa cuando están recién creadas)
cursor.execute("SELECT COUNT(*) FROM mesas")
if cursor.fetchone()[0] == 0:
    # TABLA CON LA DISPONIBILIDAD
    cursor.executemany("""
        INSERT INTO mesas (fecha, hora, capacidad, reservada) VALUES (?, ?, ?, ?)
    """, [
        # 01 de Septiembre
        ("2026-09-01", "13:30", 2, 0),
        ("2026-09-01", "13:30", 6, 0),
        ("2026-09-01", "13:30", 5, 0),
        ("2026-09-01", "13:30", 2, 0),
        ("2026-09-01", "14:00", 4, 0),
        ("2026-09-01", "21:00", 2, 1), # Reservada
        ("2026-09-01", "21:30", 6, 0),
            
        # 02 de Septiembre
        ("2026-09-02", "14:00", 2, 0),
        ("2026-09-02", "14:30", 4, 0),
        ("2026-09-02", "20:30", 4, 0),
        ("2026-09-02", "21:00", 2, 0),
            
        # 03 de Septiembre
        ("2026-09-03", "13:30", 4, 0),
        ("2026-09-03", "14:00", 8, 1), # Reservada
        ("2026-09-03", "21:00", 2, 0),
        ("2026-09-03", "22:00", 4, 0),
            
        # 04 de Septiembre
        ("2026-09-04", "14:00", 2, 0),
        ("2026-09-04", "14:30", 6, 0),
        ("2026-09-04", "21:00", 4, 0),
        ("2026-09-04", "21:30", 2, 0),
            
        # 05 de Septiembre
        ("2026-09-05", "13:30", 4, 0),
        ("2026-09-05", "14:00", 2, 0),
        ("2026-09-05", "20:30", 2, 1), # Reservada
        ("2026-09-05", "21:30", 4, 0)
    ])

    # TABLA CON LAS RESERVAS
    cursor.executemany("""
        INSERT INTO reservas (codigo, nombre, fecha, hora, personas) VALUES (?, ?, ?, ?, ?)
    """, [
        ("RES-399", "María García", "2026-09-01", "21:00", 2),
        ("RES-1099", "Carlos Rodríguez", "2026-09-03", "14:00", 7),
        ("RES-1999", "Laura Martínez", "2026-09-05", "20:30", 2)
    ])
    
conexion.commit() # Guardar cambios
conexion.close() # Cerrar conexión