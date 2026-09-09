"""
Construye un chatbot virtualmente igual al definido en chatbot_restaurante.py.
la intención es demostrar que la librería taskbot permite definir agentes simples de una manera mucho más sencilla y compacta.
"""

import sqlite3
import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta Libreria para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import TaskBotBuilder, tool
from src.debug import revisar_memoria # Para revisar la memoria en fases de desarrollo


# ------------------------------------------------------
# DEFINIMOS LAS TOOLS (esta parte es igual a la definición sin librería)
# ------------------------------------------------------
# TODO plantear la opción de que las @tool sean sólo una instrucción SQL (más fácil y breve de instaciar)
# TODO o permitir hacer cualquier de @tool pero que las instrucciones SQL sean un tipo de @tool
  
@tool
def consultar_disponibilidad(fecha: str, hora: str) -> str:
    """
    Consulta en la BBDD si hay mesas libres en una fecha y hora específicas.
    Formatos obligatorios: fecha (YYYY-MM-DD), hora (HH:MM).
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        cursor.execute(
            "SELECT capacidad FROM mesas WHERE fecha = ? AND hora = ? AND reservada = 0",
            (fecha, hora)
        )
        mesas_libres = cursor.fetchall()
        conexion.close()
        
        if not mesas_libres:
            return f"No hay mesas disponibles para el {fecha} a las {hora}."
        
        return f"Hay {len(mesas_libres)} mesa(s) disponible(s) para el {fecha} a las {hora}."
    
    except Exception as e:
        return f"Error al consultar la base de datos: {str(e)}"

@tool
def realizar_reserva(nombre: str, fecha: str, hora: str, personas: int) -> str:
    """
    Registra una reserva a nombre de un cliente marcando la mesa como ocupada.
    Formatos obligatorios: nombre, fecha (YYYY-MM-DD), hora (HH:MM) y número de personas.
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        # Busca una mesa disponible para ese momento
        cursor.execute(
            "SELECT id FROM mesas WHERE fecha = ? AND hora = ? AND capacidad >= ? AND reservada = 0 LIMIT 1",
            (fecha, hora, personas)
        )
        mesa = cursor.fetchone()
        
        if not mesa:
            conexion.close()
            return f"No se hizo la reserva porque no hay mesa libre para {personas} personas el {fecha} a las {hora}."
        
        mesa_id = mesa[0]
        codigo_reserva = f"RES-{mesa_id}" # Define un código de reserva
        
        # Hace la reserva (marca la mesa como ocupada para ese momento y crear una nueva entrada con la reserva)
        cursor.execute("UPDATE mesas SET reservada = 1 WHERE id = ?", (mesa_id,))
        cursor.execute(
            "INSERT INTO reservas (codigo, nombre, fecha, hora, personas) VALUES (?, ?, ?, ?, ?)",
            (codigo_reserva, nombre, fecha, hora, personas)
        )
        
        conexion.commit()
        conexion.close()
        
        return f"Reserva realizada: Código {codigo_reserva} a nombre de {nombre} para {personas} personas el {fecha} a las {hora}."
    
    except Exception as e:
        return f"Error al hacer la reserva: {str(e)}"

@tool
def sugerir_proxima_disponibilidad(personas: int) -> str:
    """
    Propone las opciones disponibles más próximas en la BBDD cuando el usuario no sabe qué fecha y hora elegir.
    """
    try:
        conexion = sqlite3.connect("restaurante.db")
        cursor = conexion.cursor()
        
        cursor.execute(
            """
            SELECT fecha, hora, capacidad 
            FROM mesas 
            WHERE reservada = 0 AND capacidad >= ? 
            ORDER BY fecha ASC, hora ASC 
            LIMIT 5
            """,
            (personas,)
        )
        mesas = cursor.fetchmany(5)
        conexion.close()
        
        if not mesas:
            return "No hay mesas libres disponibles en el sistema en este momento."
        
        opciones = [f"- {fecha} a las {hora}" for fecha, hora, _ in mesas]
        opciones_str = "\n".join(opciones)
        
        return f"Próximas opciones disponibles para {personas} persona(s):\n{opciones_str}"
    
    except Exception as e:
        return f"Error al buscar opciones disponibles: {str(e)}"

# ---------------------------------------------------------------------------
# Definición del chatbot a través del patrón Factory
# ---------------------------------------------------------------------------
#TODO meter que pueda leer un documentos con FAQs e información básica del negocio (investigar Retrieval Augmented Generation para meterla como @tool)
bot = (
    TaskBotBuilder(
        model="openai/gpt-oss-120b",
        provider="groq", # Se puede pasar la API Key de forma explícita con api_key="...", si no, se coge del .env
    )
    .add_chatbot_node(
        name="chatbot",
        prompt=(
            "Eres el asistente virtual oficial de reservas del restaurante. Tu objetivo es ayudar "
            "a los usuarios a consultar disponibilidad y gestionar sus reservas de forma rápida y amigable.\n\n"
            "ROL Y TONO:\n"
            "- Sé siempre cordial, profesional, claro y servicial.\n"
            "- Habla de manera natural y cercana en español.\n\n"
            "REGLAS OBLIGATORIAS DE FUNCIONAMIENTO:\n"
            "1. CONSULTA PREVIA OBLIGATORIA:\n"
            "   - NUNCA inventes, asumas o confirmes disponibilidad por tu cuenta.\n"
            "   - Llama SIEMPRE a la herramienta 'consultar_disponibilidad' antes de sugerir o realizar una reserva.\n\n"
            "2. REQUISITOS PARA FORMALIZAR RESERVAS:\n"
            "   - Para ejecutar 'realizar_reserva' necesitas ÚNICAMENTE 4 datos: "
            "nombre completo, fecha (YYYY-MM-DD), hora (HH:MM) y número de personas.\n"
            "   - PROHIBIDO pedir número de teléfono, correo electrónico o cualquier otro medio de contacto. NO disponemos de esa funcionalidad.\n"
            "   - Si falta alguno de los 4 datos obligatorios, pídeselo educadamente al usuario.\n\n"
            "3. PROHIBIDO GENERAR O ANTICIPAR CÓDIGOS DE RESERVA:\n"
            "   - NUNCA inventes, menciones o muestres un código de reserva (como 'RES-...') antes de llamar a 'realizar_reserva'.\n"
            "   - El código de reserva ÚNICAMENTE lo genera la base de datos tras ejecutar con éxito la herramienta 'realizar_reserva'.\n\n"
            "4. GESTIÓN DE INCIDENCIAS Y ALTERNATIVAS:\n"
            "   - Si la herramienta indica que NO hay disponibilidad, llama a 'sugerir_proxima_disponibilidad' indicando el número de personas.\n"
            "   - Si el cliente no sabe qué fecha/hora elegir, usa directamente 'sugerir_proxima_disponibilidad'.\n\n"
            "5. MANEJO DE ERRORES:\n"
            "   - Si una herramienta devuelve un error, comunícaselo al usuario con amabilidad y sin mostrar detalles técnicos."
        ),
        tools=[consultar_disponibilidad, realizar_reserva, sugerir_proxima_disponibilidad], # Se puede añadir revisar_memoria si se quiere ver la memoria
    )
    .with_summarization(threshold=6, keep=2) # Si hay más de 6 mensajes guardados se resumen los 4 primeros y se dejan los 2 últimos
    .with_sqlite_memory("chat_memory.sqlite") # Hay persistencia de mensajes basándose en SQLite
    .build()
)

if __name__ == "__main__":
    bot.draw("chatbot_restaurante_Libreria_graph.png")   # Hacemos el diagrama de la estructura del sistema
    bot.chat(console=True, thread_id="cliente_sesion_001")
