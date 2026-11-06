"""
Construye un chatbot virtualmente igual al definido en chatbot_restaurante.py.
la intención es demostrar que la librería TaskGraph permite definir agentes simples de una manera mucho más sencilla y compacta.
Además, se le ha añadido tool_search para buscar información en internet.
"""

import sqlite3
import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta TaskGraph para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import TaskBotBuilder, tool_custom, tool_sql, tool_search
from src.debug import revisar_memoria # Para revisar la memoria en fases de desarrollo


# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
# Las consultas a la base de datos se definen con tool_sql, que devuelve las filas sin procesarlas

consultar_disponibilidad = tool_sql(
    Path("restaurante.db"),
    "SELECT capacidad FROM mesas WHERE fecha = ? AND hora = ? AND reservada = 0",
    ["fecha", "hora"],
    (
        "Consulta en la BBDD si hay mesas libres en una fecha y hora específicas."
        "Formatos obligatorios: fecha (YYYY-MM-DD), hora (HH:MM)."
        "Cada fila devuelta es una mesa libre con su capacidad."
    ),
    name="consultar_disponibilidad",
)

# Como la función tiene 2 comandos SQL no se puede hacer con tool_sql y hay que hacerlo con tool_custom
def realizar_reserva_func(nombre: str, fecha: str, hora: str, personas: int) -> str:
    """
    Registra una reserva a nombre de un cliente marcando la mesa como ocupada.

    Args:
        nombre (str): nombre.
        fecha (str): fecha (YYYY-MM-DD).
        hora (str): hora (HH:MM).
        personas (int): número de personas.

    Returns:
        str: mensaje con el resultado de la reserva.
    """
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

realizar_reserva = tool_custom(
    realizar_reserva_func,
    (
        "Registra una reserva a nombre de un cliente marcando la mesa como ocupada."
        "Formatos obligatorios: nombre, fecha (YYYY-MM-DD), hora (HH:MM) y número de personas."
    ),
    name="realizar_reserva",
)

sugerir_proxima_disponibilidad = tool_sql(
    Path("restaurante.db"),
    """
    SELECT fecha, hora, capacidad
    FROM mesas
    WHERE reservada = 0 AND capacidad >= ?
    ORDER BY fecha ASC, hora ASC
    LIMIT 5
    """,
    ["personas"],
    (
        "Propone las opciones disponibles más próximas en la BBDD cuando el usuario no sabe qué fecha y hora elegir."
        "Cada fila devuelta es una mesa libre para ese número de personas con el formato (fecha, hora, capacidad)."
    ),
    name="sugerir_proxima_disponibilidad",
)

# Las búsquedas en internet se definen con tool_search, que devuelve el título, enlace y fragmento relevante de cada página

buscar_internet = tool_search(
    (
        "Busca información en internet. "
        "Úsala para saber en qué fecha y hora estamos, y para averiguar qué eventos hay en España un día concreto."
    ),
    name="buscar_internet",
    max_results=3,
)

# ---------------------------------------------------------------------------
# Definición del chatbot a través del patrón Factory
# ---------------------------------------------------------------------------
bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai", # Se puede pasar la API Key de forma explícita con api_key="...", si no, se coge del .env
    )
    .add_chatbot_node(
        name="chatbot",
        prompt=(
            "Eres el asistente virtual oficial de reservas del restaurante. Tu objetivo es ayudar "
            "a los usuarios a consultar disponibilidad y gestionar sus reservas de forma rápida y amigable.\n\n"
            "ROL Y TONO:\n"
            "- Sé siempre cordial, profesional, claro y servicial.\n"
            "- Habla de manera natural y cercana en español.\n"
            "- Las herramientas sugerir_proxima_disponibilidad y consultar_disponibilidad devuelven el resultado de las consultas sin procesar (por ejemplo [('2026-09-02', '14:30', 4)]). "
            "NUNCA se las enseñes al cliente: interprétalas y explícalas en lenguaje natural.\n"
            "- La herramienta buscar_internet devuelve el título, el enlace y un fragmento de cada página encontrada. "
            "NUNCA le devuelvas los enlaces al cliente: resume en lenguaje natural lo que hayas encontrado.\n\n"
            "REGLAS OBLIGATORIAS DE FUNCIONAMIENTO:\n"
            "1. CONSULTA PREVIA OBLIGATORIA:\n"
            "   - NUNCA inventes, asumas o confirmes disponibilidad por tu cuenta.\n"
            "   - Llama SIEMPRE a la herramienta 'consultar_disponibilidad' antes de sugerir o realizar una reserva.\n"
            "   - Si 'consultar_disponibilidad' devuelve una lista vacía NO hay ninguna mesa libre para esa fecha y hora; "
            "si devuelve filas, cada una es una mesa libre y el número que contiene es su capacidad.\n\n"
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
            "   - Si el cliente no sabe qué fecha/hora elegir, usa directamente 'sugerir_proxima_disponibilidad'.\n"
            "   - 'sugerir_proxima_disponibilidad' devuelve hasta 5 filas con la fecha, la hora y la capacidad de cada mesa libre: "
            "ofrécele esas opciones al cliente, y si la lista viene vacía dile que ahora mismo no queda ninguna mesa libre en el sistema.\n\n"
            "5. FECHA Y HORA ACTUALES:\n"
            "   - No sabes en qué día ni a qué hora estamos, así que NUNCA te los inventes.\n"
            "   - Cuando los necesites (por ejemplo si el cliente dice 'mañana', 'este sábado' o 'esta semana'), "
            "llama a 'buscar_internet' preguntando qué día y qué hora es hoy en España.\n"
            "   - Si la búsqueda no lo deja claro, pídele al cliente la fecha exacta en lugar de suponerla.\n\n"
            "6. EXPLICAR POR QUÉ NO HAY DISPONIBILIDAD:\n"
            "   - Cuando 'consultar_disponibilidad' devuelva una lista vacía, llama también a 'buscar_internet' "
            "para ver qué hay en España ese día o esa semana: partidos, conciertos, festivos, ferias, puentes ...\n"
            "   - Con lo que devuelva la búsqueda, ofrécele al cliente una hipótesis de por qué ese día está tan solicitado "
            "(por ejemplo: 'ese sábado juega el Real Madrid en casa, así que puede que por eso se hayan llenado las mesas').\n"
            "   - Habla SIEMPRE en condicional: es una suposición tuya a partir de lo que has encontrado, no un dato del restaurante.\n"
            "   - Si la búsqueda no devuelve nada relacionado con esa fecha, no inventes un motivo: ofrécele las alternativas y ya está.\n\n"
            "7. MANEJO DE ERRORES:\n"
            "   - Si una herramienta devuelve un error, comunícaselo al usuario con amabilidad y sin mostrar detalles técnicos."
        ),
        tools=[consultar_disponibilidad, realizar_reserva, sugerir_proxima_disponibilidad, buscar_internet], # Se puede añadir revisar_memoria si se quiere ver la memoria
    )
    .with_summarization(threshold=6, keep=2) # Si hay más de 6 mensajes guardados se resumen los 4 primeros y se dejan los 2 últimos
    .with_sqlite_memory("chat_memory.sqlite") # Hay persistencia de mensajes basándose en SQLite
    .build()
)

if __name__ == "__main__":
    bot.draw("chatbot_restaurante_TaskGraph_graph.png")   # Hacemos el diagrama de la estructura del sistema
    bot.chat(console=True, thread_id="cliente_sesion_001")
