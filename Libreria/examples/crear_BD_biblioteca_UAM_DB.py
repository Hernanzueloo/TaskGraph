"""
Crea la base de datos de la biblioteca sobre la que trabaja el agente definido en chatbot_UAM.py.
"""

import sqlite3
from pathlib import Path

db_path = Path("UAM_biblioteca.db")

if db_path.exists():
    db_path.unlink()

conexion = sqlite3.connect("UAM_biblioteca.db")
cursor = conexion.cursor()

# ---------------------------------------------------------------------------
# CREAMOS LAS TABLAS
# ---------------------------------------------------------------------------

# Tabla con la información de los alumnos
cursor.execute("""
    CREATE TABLE IF NOT EXISTS alumnos (
        NIA INTEGER PRIMARY KEY,
        nombre_s TEXT NOT NULL,
        apellido_s TEXT NOT NULL,
        fecha_nacimiento TEXT NOT NULL,
        anyo_entrada INTEGER NOT NULL,
        email TEXT NOT NULL
    )
""")
    
# Tabla con la información de las salas de estudio
cursor.execute("""
    CREATE TABLE IF NOT EXISTS salas_de_estudio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        ubicacion TEXT,
        capacidad INTEGER NOT NULL,
        enchufes BOOLEAN,
        acceso_silla_ruedas BOOLEAN
    )
""")

# Tabla con las reservas
cursor.execute("""
    CREATE TABLE IF NOT EXISTS reservas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        NIA INTEGER NOT NULL,
        id_sala INTEGER NOT NULL,
        dia TEXT NOT NULL,
        hora_inicio TEXT NOT NULL,
        hora_fin TEXT NOT NULL
    )
""")
    
# ---------------------------------------------------------------------------
# POBLAMOS LAS TABLAS
# ---------------------------------------------------------------------------

# TABLA CON LOS ALUMNOS
cursor.executemany("""
    INSERT INTO alumnos (NIA, nombre_s, apellido_s, fecha_nacimiento, anyo_entrada, email) VALUES (?, ?, ?, ?, ?, ?)
""", [
    (466070, "Alejandro", "Garcia Hernando", "9/8/2003", 2021, "alejandro.garciah@estudiante.uam.es"),
    (100000, "Juan", "de Lara Jaramillo", "1/1/2000", 2020, "juan.delara@uam.es"),
    (431205, "Lucia", "Fernandez Ortega", "14/3/2004", 2022, "lucia.fernandez@estudiante.uam.es"),
    (428910, "Marcos", "Ruiz Delgado", "2/11/2003", 2021, "marcos.ruiz@estudiante.uam.es"),
    (455312, "Sara", "Moreno Vidal", "27/5/2005", 2023, "sara.moreno@estudiante.uam.es"),
    (447806, "Daniel", "Castro Iglesias", "8/2/2004", 2022, "daniel.castro@estudiante.uam.es"),
    (462119, "Elena", "Navarro Prieto", "19/9/2005", 2023, "elena.navarro@estudiante.uam.es"),
    (419574, "Pablo", "Serrano Cabrera", "30/6/2002", 2020, "pablo.serrano@estudiante.uam.es"),
    (470233, "Marta", "Gil Redondo", "12/12/2006", 2024, "marta.gil@estudiante.uam.es"),
    (438461, "Carlos", "Blanco Herrera", "5/4/2003", 2021, "carlos.blanco@estudiante.uam.es"),
    (452087, "Andrea", "Vega Lozano", "23/7/2004", 2022, "andrea.vega@estudiante.uam.es"),
    (465940, "Javier", "Dominguez Rubio", "16/10/2005", 2023, "javier.dominguez@estudiante.uam.es"),
    (473658, "Nerea", "Campos Alonso", "1/3/2006", 2024, "nerea.campos@estudiante.uam.es"),
    (424193, "Alvaro", "Santos Bermudez", "9/1/2002", 2020, "alvaro.santos@estudiante.uam.es"),
    (459726, "Claudia", "Reyes Pascual", "4/8/2005", 2023, "claudia.reyes@estudiante.uam.es"),
    (481034, "Hugo", "Marin Esteban", "21/2/2007", 2025, "hugo.marin@estudiante.uam.es"),
    (445619, "Irene", "Lorenzo Cuesta", "13/5/2004", 2022, "irene.lorenzo@estudiante.uam.es"),
    (468375, "Adrian", "Ortiz Sanchez", "26/11/2005", 2023, "adrian.ortiz@estudiante.uam.es"),
    (476802, "Paula", "Nieto Carrasco", "7/7/2006", 2024, "paula.nieto@estudiante.uam.es"),
    (483517, "Sergio", "Aguilar Montes", "18/4/2007", 2025, "sergio.aguilar@estudiante.uam.es")
])

# TABLA CON LAS SALAS DE ESTUDIO
cursor.executemany("""
    INSERT INTO salas_de_estudio (nombre, ubicacion, capacidad, enchufes, acceso_silla_ruedas) VALUES (?, ?, ?, ?, ?)
""", [
    ("Sala 1", "Segunda planta de la biblioteca de la EPS", 4, True, False),
    ("Sala 2", "Segunda planta de la biblioteca de la EPS", 5, True, False),
    ("Sala 3", "Tercera planta de la biblioteca de la EPS", 3, True, True),
    ("Sala 4", "Tercera planta de la biblioteca de la EPS", 4, True, True)
])

# TABLA CON LAS RESERVAS
cursor.executemany("""
    INSERT INTO reservas (NIA, id_sala, dia, hora_inicio, hora_fin) VALUES (?, ?, ?, ?, ?)
""", [
    (466070, 1, "21/09/2026", "16:00", "19:00"),
    (100000, 2, "21/09/2026", "09:00", "11:00"),
    (431205, 3, "21/09/2026", "12:00", "14:00"),
    (428910, 1, "22/09/2026", "10:00", "12:00"),
    (455312, 4, "22/09/2026", "16:00", "18:00"),
    (447806, 2, "23/09/2026", "09:30", "11:30"),
    (462119, 3, "23/09/2026", "15:00", "17:00"),
    (419574, 1, "24/09/2026", "08:00", "10:00"),
    (470233, 4, "24/09/2026", "11:00", "13:00"),
    (438461, 2, "25/09/2026", "17:00", "20:00")
])
    
conexion.commit() # Guardar cambios
conexion.close() # Cerrar conexión