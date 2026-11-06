"""
Sirve para visualizar el contenido de una base de datos de SQLite en tiempo real (latencia de $segundos_latencia segundos).
Se pasa el nombre del archivo por parámetro. Por ejemplo: python3 monitor.py restaurante.db.
"""

import sqlite3
import time
import os
import sys

segundos_latencia=3
# Función principal para imprimir el contenido
def imprimir_contenido_db(db_path: str):
    # Comprobamos que el archivo exista
    if not os.path.exists(db_path):
        print(f"La base de datos {db_path} todavía no se ha creado.")
        return

    try:
        conexion = sqlite3.connect(db_path)
        cursor = conexion.cursor()

        # Limpiamos la pantalla
        os.system('cls' if os.name == 'nt' else 'clear')

        # Obtiene las tablas definidas en el archivo
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        )
        tablas = cursor.fetchall()

        # Impresión del contenido de la base de datos
        print(f"Contenido de {os.path.basename(db_path)}")
        if not tablas:
            print("BASE DE DATOS VACÍA")
        else:
            for tupla in tablas:
                nombre_tabla = tupla[0]
                print(f"\n--------- TABLA: {nombre_tabla} ---------")
                cursor.execute(f"SELECT * FROM {nombre_tabla}")
                
                columnas = [desc[0] for desc in cursor.description]
                filas = cursor.fetchall()

                if not filas:
                    print("TABLA VACÍA")
                else:
                    encabezado = " | ".join(columnas)
                    print(encabezado)
                    print("-" * len(encabezado))

                    # Imprimimos el contenido
                    for fila in filas:
                        valores = []
                        for val in fila:
                            if val is None:
                                valores.append("NULL")
                            else:
                                valores.append(str(val))                                
                        print(" | ".join(valores))

        conexion.close()

    except sqlite3.Error as e:
        print(f"Error en imprimir_contenido_db: {e}")

if __name__ == "__main__":
    # Control de errores + obtener el path de la base de datos
    if len(sys.argv) < 2:
        print("Uso: python monitor.py <archivo_bd>")
        sys.exit(1)
    db_path = sys.argv[1] 

    # Ejecución en bucle de imprimir_contenido_db   
    try:
        while True:
            imprimir_contenido_db(db_path)
            time.sleep(segundos_latencia)
    except KeyboardInterrupt:
        sys.exit(0)