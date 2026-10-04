"""
Construye un chatbot que simula un asistente de la UAM, ofreciendo a los usuarios distintos servicios de forma automatizada.
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta Libreria para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import TaskBotBuilder, KnowledgeBase, get_embeddings_model, tool_save, tool_set, tool_custom, tool_sql, tool_search
from src.debug import revisar_memoria # Para revisar la memoria en fases de desarrollo

HORA_APERTURA_SALAS_ESTUDIO = "17:00" # Las salas de estudio de la UAM sólo se pueden reservar de 17:00 a 20:00
HORA_CIERRE_SALAS_ESTUDIO = "20:00"

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
buscar_pagina_UAM = tool_search(
    (
        "Busca información en la página de la Universidad Autónoma de Madrid (UAM)."
        "Úsala cuando no tengas la información para responder la pregunta del usuario. SÓLO úsala para buscar información de la UAM."
    ),
    name="buscar_pagina_UAM",
    max_results=3,
    include_domains=["uam.es"],
)

obtener_salas = tool_sql(
    Path("UAM_biblioteca.db"),
    "SELECT * FROM salas_de_estudio",
    [],
    (
        "Consulta las salas de estudio registradas en la base de datos que se pueden reservar en la Universidad Autónoma de Madrid."
        "Cada fila devuelta está compuesta por: identificador de la sala, nombre de la sala, texto explicativo de la ubicacion, capacidad, si tiene o no enchufes, si se puede acceder con silla de ruedas."
    ),
    name="obtener_salas",
)

def validar_NIA(valor):
    """
    Comprueba que el NIA sea un entero estrictamente positivo.

    Args:
        valor (int): NIA.

    Returns:
        str: la cadena vacía si el valor es válido, un mensaje de error si no lo es.
    """
    if isinstance(valor, int) and valor > 0:
        return ""
    return "Error porque 'NIA' debe ser un número entero estrictamente positivo."

guardar_NIA = tool_save(
    "NIA",
    "Guarda el NIA (Número de Identificación del Alumno). Es un entero positivo",
    name="guardar_NIA",
    tipo=int,
    validator=validar_NIA,
)

def validar_id_sala(valor):
    """
    Comprueba que el id de la sala sea un entero estrictamente positivo.

    Args:
        valor (int): id de la sala.

    Returns:
        str: la cadena vacía si el valor es válido, un mensaje de error si no lo es.
    """
    if isinstance(valor, int) and valor > 0:
        return ""
    return "Error porque 'id_sala' debe ser un número entero estrictamente positivo."

guardar_id_sala = tool_save(
    "id_sala",
    "Guarda el identificador de la sala de estudio que se quiere reservar. Es un entero positivo que se obtiene con la herramienta obtener_salas",
    name="guardar_id_sala",
    tipo=int,
    validator=validar_id_sala,
)

def validar_dia(valor):
    """
    Comprueba que el día de la reserva sea una fecha con el formato DD/MM/AAAA.

    Args:
        valor (str): día de la reserva.

    Returns:
        str: la cadena vacía si el valor es válido, un mensaje de error si no lo es.
    """
    try:
        if datetime.strptime(valor, "%d/%m/%Y").strftime("%d/%m/%Y") == valor:
            return ""
    except (TypeError, ValueError):
        pass
    return "Error porque 'dia' debe ser una fecha con el formato DD/MM/AAAA."

guardar_dia = tool_save(
    "dia",
    "Guarda el día en el que se quiere reservar la sala de estudio. Tiene el formato DD/MM/AAAA",
    name="guardar_dia",
    validator=validar_dia,
)

def validar_hora(valor):
    """
    Comprueba que la hora tenga el formato HH:MM y esté dentro del horario en el que se pueden reservar las salas de estudio.

    Args:
        valor (str): hora de inicio o de fin de la reserva.

    Returns:
        str: la cadena vacía si el valor es válido, un mensaje de error si no lo es.
    """
    try:
        hora = datetime.strptime(valor, "%H:%M")
    except (TypeError, ValueError):
        return "Error porque la hora debe tener el formato HH:MM."

    if hora.strftime("%H:%M") != valor:
        return "Error porque la hora debe tener el formato HH:MM."

    if hora < datetime.strptime(HORA_APERTURA_SALAS_ESTUDIO, "%H:%M") or hora > datetime.strptime(HORA_CIERRE_SALAS_ESTUDIO, "%H:%M"):
        return f"Error porque las salas de estudio de la UAM sólo se pueden reservar de {HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}."

    return ""

guardar_hora_inicio = tool_save(
    "hora_inicio",
    f"Guarda la hora a la que empieza la reserva de la sala de estudio. Tiene el formato HH:MM y las salas sólo se pueden reservar de {HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}",
    name="guardar_hora_inicio",
    validator=validar_hora,
)

guardar_hora_fin = tool_save(
    "hora_fin",
    f"Guarda la hora a la que termina la reserva de la sala de estudio. Tiene el formato HH:MM y las salas sólo se pueden reservar de {HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}",
    name="guardar_hora_fin",
    validator=validar_hora,
)

# No se puede usar tool_sql porque la función es más que una sólo consulta SQL
def consultar_disponibilidad_salas_func(dia: str) -> str:
    """
    Consulta qué salas de estudio están libres un día concreto y cuando.

    Args:
        dia (str): día que se quiere consultar (DD/MM/AAAA).

    Returns:
        str: mensaje con la disponibilidad de cada sala o el mensaje de error.
    """
    error = validar_dia(dia)
    if error:
        return f"Error al consultar la disponibilidad de las salas de estudio para el día {dia}. {error}"

    conexion = None
    try:
        conexion = sqlite3.connect(Path("UAM_biblioteca.db"))
        cursor = conexion.cursor()

        salas = cursor.execute("SELECT id, nombre, ubicacion, capacidad FROM salas_de_estudio ORDER BY id").fetchall()
        if not salas:
            return "No hay ninguna sala de estudio registrada en la base de datos."

        lineas = [f"Disponibilidad de las salas de estudio el {dia} (sólo se pueden reservar de {HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}):"]
        for id_sala, nombre, ubicacion, capacidad in salas:
            reservas = cursor.execute(
                "SELECT hora_inicio, hora_fin FROM reservas WHERE id_sala = ? AND dia = ? ORDER BY hora_inicio",
                (id_sala, dia),
            ).fetchall()

            # Buscamos los huecos libres de cada sala
            libres = []
            inicio_hueco = HORA_APERTURA_SALAS_ESTUDIO
            for hora_inicio, hora_fin in reservas:
                inicio_reserva = max(hora_inicio, HORA_APERTURA_SALAS_ESTUDIO)
                fin_reserva = min(hora_fin, HORA_CIERRE_SALAS_ESTUDIO)

                if inicio_reserva > inicio_hueco:
                    libres.append(f"de {inicio_hueco} a {inicio_reserva}")
                if fin_reserva > inicio_hueco:
                    inicio_hueco = fin_reserva

            if inicio_hueco < HORA_CIERRE_SALAS_ESTUDIO:
                libres.append(f"de {inicio_hueco} a {HORA_CIERRE_SALAS_ESTUDIO}")

            if libres:
                disponibilidad = "libre " + " y ".join(libres)
            else:
                disponibilidad = "sin ningún hueco libre"

            lineas.append(f"- {nombre} (identificador {id_sala}, {ubicacion}, capacidad {capacidad} personas): {disponibilidad}.")

        return "\n".join(lineas)

    except sqlite3.Error as e:
        return f"Error al consultar la disponibilidad de las salas de estudio para el día {dia}. {e}"
    finally:
        if conexion is not None:
            conexion.close()

consultar_disponibilidad_salas = tool_custom(
    consultar_disponibilidad_salas_func,
    (
        "Consulta qué salas de estudio de la Universidad Autónoma de Madrid están libres un día concreto y cuando."
        "Hay que indicarle el día con el formato DD/MM/AAAA"
    ),
    name="consultar_disponibilidad_salas",
)

# Tool para obtener la fecha actual para que el LLM entienda conceptos como "mañana"
def obtener_fecha_actual_func() -> str:
    """
    Obtiene la fecha de hoy.

    Returns:
        str: día de la semana y fecha de hoy con el formato DD/MM/AAAA.
    """
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    hoy = datetime.now()
    return f"Hoy es {dias[hoy.weekday()]}, {hoy.strftime('%d/%m/%Y')}."

obtener_fecha_actual = tool_custom(
    obtener_fecha_actual_func,
    (
        "Devuelve el día de la semana y la fecha de hoy con el formato DD/MM/AAAA. "
        "Úsala siempre que el usuario hable de fechas relativas como 'hoy', 'mañana', 'este viernes' o 'la semana que viene'"
    ),
    name="obtener_fecha_actual",
)

# Tool para que chatbot_confirmar_reserva marque la reserva como confirmada
confirmar_reserva = tool_set(
    "reserva_confirmada",
    "Marca que el usuario ha confirmado explícitamente la reserva de la sala de estudio. NO la uses si el usuario no ha dicho claramente que la quiere confirmar",
    name="confirmar_reserva",
    value=True,
)

# state es inyectado por LangGraph, no lo pasa el LLM
def resumen_reserva_func(state) -> str:
    """
    Devuelve los datos de la reserva que están guardados en el estado del chatbot.

    Args:
        state (dict): estado del chatbot (memoria).

    Returns:
        str: mensaje con los datos de la reserva pendiente de confirmar.
    """
    NIA = state.get("NIA")
    id_sala = state.get("id_sala")
    dia = state.get("dia")
    hora_inicio = state.get("hora_inicio")
    hora_fin = state.get("hora_fin")

    if not NIA or not id_sala or not dia or not hora_inicio or not hora_fin:
        return (
            "Todavía no están guardados todos los datos de la reserva. "
            f"NIA: {NIA}. Identificador de la sala: {id_sala}. Día: {dia}. Hora de inicio: {hora_inicio}. Hora de fin: {hora_fin}."
        )

    return (
        f"Datos de la reserva pendiente de confirmar. NIA del alumno: {NIA}. Identificador de la sala: {id_sala}. "
        f"Día: {dia}. Hora de inicio: {hora_inicio}. Hora de fin: {hora_fin}."
    )

resumen_reserva = tool_custom(
    resumen_reserva_func,
    (
        "Devuelve los datos de la reserva de la sala de estudio que están guardados y que son los que se van a reservar: "
        "el NIA del alumno, el identificador de la sala, el día, la hora de inicio y la hora de fin. Se llama sin argumentos"
    ),
    name="resumen_reserva",
)

# ------------------------------------------------------
# Bases de conocimiento (RAG)
# ------------------------------------------------------
embeddings_model = get_embeddings_model("huggingface") # TODO cambiar a openai

knowledgebase_QandA_general = KnowledgeBase(
    Path("UAM_FAQs.txt"),
    embeddings_model
)

knowledgebase_notas_corte = KnowledgeBase(
    Path("UAM_notas_corte.txt"),
    embeddings_model
)

# ------------------------------------------------------
# Función para reservar de una sala de estudio
# ------------------------------------------------------
def reservar_sala_estudio(state) -> str:
    """
    Función encargada de reservar una sala de estudio una vez toda la información ya se ha obtenido.

    Args:
        state (dict): estado del chatbot (memoria).

    Returns:
        str: mensaje con la confirmación de la reserva o con el motivo por el que no se ha podido hacer.
    """
    NIA = state.get("NIA")
    id_sala = state.get("id_sala")
    dia = state.get("dia")
    hora_inicio = state.get("hora_inicio")
    hora_fin = state.get("hora_fin")

    # Comprobamos que no faltan datos
    if not NIA or not id_sala or not dia or not hora_inicio or not hora_fin:
        return (
            "No se ha podido hacer la reserva de la sala de estudio porque faltan datos. "
            "Para hacer una reserva es necesario el NIA del alumno, la sala, el día, la hora de inicio y la hora de fin."
        )
    
    if hora_inicio >= hora_fin:
        return f"No se ha podido hacer la reserva de la sala de estudio porque la hora de inicio ({hora_inicio}) no es anterior a la hora de fin ({hora_fin})."

    conexion = None
    try:
        conexion = sqlite3.connect(Path("UAM_biblioteca.db"))
        cursor = conexion.cursor()

        # Obtenemos el email del alumno
        alumno = cursor.execute("SELECT email FROM alumnos WHERE NIA = ?", (NIA,)).fetchone()
        if alumno is None:
            return f"No se ha podido hacer la reserva de la sala de estudio porque no hay ningún alumno registrado con el NIA {NIA}."

        # Comprobamos que la sala exista
        sala = cursor.execute("SELECT nombre FROM salas_de_estudio WHERE id = ?", (id_sala,)).fetchone()
        if sala is None:
            return f"No se ha podido hacer la reserva de la sala de estudio porque no existe ninguna sala con el identificador {id_sala}."

        # Comprobamos que la sala esté libre en la franja de tiempo indicada
        ocupada = cursor.execute(
            "SELECT hora_inicio, hora_fin FROM reservas WHERE id_sala = ? AND dia = ? AND hora_inicio < ? AND hora_fin > ?",
            (id_sala, dia, hora_fin, hora_inicio),
        ).fetchone()
        if ocupada is not None:
            return f"No se ha podido hacer la reserva de la sala de estudio porque la {sala[0]} ya está reservada el {dia} de {ocupada[0]} a {ocupada[1]}."

        # Guardamos la reserva
        cursor.execute(
            "INSERT INTO reservas (NIA, id_sala, dia, hora_inicio, hora_fin) VALUES (?, ?, ?, ?, ?)",
            (NIA, id_sala, dia, hora_inicio, hora_fin),
        )
        conexion.commit()
    except sqlite3.Error as e:
        return f"No se ha podido hacer la reserva de la sala de estudio por un error en la base de datos: {e}"
    finally:
        if conexion is not None:
            conexion.close()

    return (
        f"Reserva confirmada: {sala[0]} el día {dia} de {hora_inicio} a {hora_fin}, a nombre del alumno con NIA {NIA}. "
        f"Se le ha mandado un mail a la dirección de email {alumno[0]} con toda la información de la reserva."
    )


# ---------------------------------------------------------------------------
# Definición del subchatbot de reservas a través del patrón Factory
# ---------------------------------------------------------------------------
bot_reservas = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
    )
    .with_state(
        # Información general del usuario
        "NIA",          # Número de Identificación del Alumno

        # Información para la reserva de salas de estudio
        "id_sala",
        "dia",
        "hora_inicio",
        "hora_fin",
        "reserva_confirmada",   # Bool para que el usuario confirme la reserva
    )
    .add_chatbot_node(
        name="chatbot_reserva_sala_estudio",
        prompt=(
            "Eres el encargado gestionar las reservas de las salas de estudio de la UAM.\n"
            "Para obtener las salas de estudio que se pueden reservas en la Universidad Autónoma de Madrid, usa la herramienta obtener_salas.\n"
            "Para saber qué salas están libres un día concreto y en qué franjas horarias, usa la herramienta 'consultar_disponibilidad_salas', pasándole el día con el "
            "formato DD/MM/AAAA. Úsala cuando el usuario pregunte por la disponibilidad y también antes de guardar las horas, para comprobar que la sala que ha elegido "
            "está libre en la franja que quiere.\n"
            "Para reservar una sala de estudio el usuario debe indicar la sala, la fecha, la hora de inicio y fin de reserva, y su NIA (Número de Identificación del Alumno).\n"
            "Cuando sepas el NIA del usuario usa la herramienta 'guardar_NIA' para almacenarlo en el estado.\n"
            "Cuando sepas qué sala quiere reservar usa la herramienta 'guardar_id_sala' para almacenar su identificador en el estado. "
            "Si el usuario no te da el identificador de la sala, sino su nombre o su ubicación, usa antes 'obtener_salas' para saber qué identificador le corresponde.\n"
            "Cuando sepas el día de la reserva usa la herramienta 'guardar_dia' para almacenarlo en el estado, con el formato DD/MM/AAAA.\n"
            "Cuando sepas la hora a la que empieza la reserva usa la herramienta 'guardar_hora_inicio' para almacenarla en el estado, con el formato HH:MM.\n"
            "Cuando sepas la hora a la que termina la reserva usa la herramienta 'guardar_hora_fin' para almacenarla en el estado, con el formato HH:MM.\n"
            f"Las salas de estudio sólo se pueden reservar de {HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}, así que si el usuario pide una franja fuera de ese horario explícaselo y pídele otra.\n"
            "Pregunta al usuario los datos que te falten, de uno en uno, pero NUNCA te los inventes ni los des por supuestos: guarda sólo lo que te haya dicho él.\n"
            "Por tu cuenta no sabes en qué día estamos, así que si el usuario te dice 'hoy', 'mañana', 'el jueves' o algo parecido, usa la herramienta 'obtener_fecha_actual' "
            "para saber la fecha de hoy y el día de la semana, calcula a partir de ahí la fecha que te pide y dísela al usuario al guardarla, para que pueda corregirte si "
            "te has equivocado. NUNCA supongas la fecha sin haber llamado antes a esa herramienta.\n"
            "Cada reserva es de una única sala y de un único día.\n"
            "NO confirmes tú la reserva ni digas que ya está hecha: tu trabajo es sólo recoger y guardar los datos. En cuanto los tengas todos, el asistente pasa solo al paso "
            "en el que se le pide al usuario que confirme la reserva, así que si ya los tienes no vuelvas a guardarlos ni los preguntes otra vez, responde con un mensaje corto.\n"
            "Si una herramienta de guardado devuelve un error, explica al usuario cuál es el problema y pídele otra vez ese dato; no vuelvas a llamarla con el mismo valor.\n"
            "No inventes salas, identificadores, horarios ni disponibilidad: todo lo que digas sobre las salas tiene que venir de 'obtener_salas' o de 'consultar_disponibilidad_salas'.\n"
            "Si el usuario te pregunta algo que no tiene que ver con las salas de estudio ni con su reserva, dile que en este momento sólo puedes ayudarle con eso.\n"
            "NUNCA te inventes una respuesta. Si no la puedes responder con la información devuelta por las herramientas, di que no tienes esa información."
        ),
        tools=[
            obtener_salas, consultar_disponibilidad_salas, obtener_fecha_actual,
            guardar_NIA, guardar_id_sala, guardar_dia, guardar_hora_inicio, guardar_hora_fin,
        ],
        required_fields=["NIA", "id_sala", "dia", "hora_inicio", "hora_fin"],
        goto="chatbot_confirmar_reserva",
    )
    .add_chatbot_node(
        name="chatbot_confirmar_reserva",
        prompt=(
            "Eres el encargado de que el usuario confirme la reserva de la sala de estudio antes de que se haga.\n"
            "Lo PRIMERO que tienes que hacer SIEMPRE, en cada mensaje y antes de responder nada, es llamar a la herramienta 'resumen_reserva', que te devuelve los datos "
            "de la reserva tal y como están guardados, que son exactamente los que se van a reservar.\n"
            "Resúmeselos al usuario con claridad y pregúntale si quiere confirmar la reserva. Usa SIEMPRE los datos que te devuelva 'resumen_reserva', NUNCA los que creas "
            "recordar de la conversación, porque los mensajes antiguos se resumen y pueden desaparecer.\n"
            "Cuando el usuario diga que sí de forma explícita, usa la herramienta 'confirmar_reserva' para dejar constancia de que la ha confirmado.\n"
            "NUNCA uses 'confirmar_reserva' si el usuario no ha dicho claramente que sí: si duda, si pregunta algo o si quiere cambiar algún dato, no la llames.\n"
            "Si el usuario quiere cambiar algún dato de la reserva, corrígelo tú con la herramienta de guardado que le corresponda, que sobrescribe el valor guardado:\n"
            "- 'guardar_NIA' para cambiar el NIA del alumno.\n"
            "- 'guardar_id_sala' para cambiar la sala. Si el usuario te da su nombre o su ubicación en vez del identificador, usa antes 'obtener_salas' para saber cuál le corresponde.\n"
            "- 'guardar_dia' para cambiar el día, con el formato DD/MM/AAAA. Si el usuario habla de fechas relativas como 'mañana' o 'el jueves', usa antes "
            "'obtener_fecha_actual' para calcularla, NUNCA la supongas.\n"
            "- 'guardar_hora_inicio' y 'guardar_hora_fin' para cambiar las horas de inicio y fin, con el formato HH:MM. Las salas sólo se pueden reservar de "
            f"{HORA_APERTURA_SALAS_ESTUDIO} a {HORA_CIERRE_SALAS_ESTUDIO}.\n"
            "Si el cambio afecta a la sala, al día o a las horas, usa 'consultar_disponibilidad_salas' con el día de la reserva para comprobar que la sala está libre en esa franja "
            "y, si no lo está, díselo al usuario y no guardes el cambio.\n"
            "Guarda sólo los cambios que el usuario te pida, NUNCA te inventes ni supongas ningún dato. Si una herramienta de guardado devuelve un error, explica al usuario cuál "
            "es el problema y pídele otra vez ese dato; no vuelvas a llamarla con el mismo valor.\n"
            "Después de cambiar un dato, vuelve a llamar a 'resumen_reserva', enséñale al usuario los datos actualizados y pregúntale otra vez si quiere confirmar la reserva. "
            "NUNCA llames a 'confirmar_reserva' en el mismo mensaje en el que has cambiado un dato: el usuario tiene que ver antes los datos nuevos.\n"
            "NO digas que la reserva ya está hecha ni la des por buena: en cuanto el usuario la confirme, el sistema la hace y le da la confirmación.\n"
            "Responde siempre en español, de forma breve, cordial y clara."
        ),
        tools=[
            resumen_reserva, confirmar_reserva, revisar_memoria,
            obtener_salas, consultar_disponibilidad_salas, obtener_fecha_actual,
            guardar_NIA, guardar_id_sala, guardar_dia, guardar_hora_inicio, guardar_hora_fin,
        ],
        required_fields=["NIA", "id_sala", "dia", "hora_inicio", "hora_fin", "reserva_confirmada"],
        goto="hacer_reserva_sala_estudio",
    )
    .add_action_node(
        "hacer_reserva_sala_estudio",
        action=reservar_sala_estudio,
        resets={"id_sala": None, "dia": None, "hora_inicio": None, "hora_fin": None, "reserva_confirmada": None},
    )
    .with_summarization(threshold=12, keep=4) # Si hay más de 12 mensajes guardados se resumen los 8 primeros y se dejan los 4 últimos
    .with_sqlite_memory("chatbot_UAM_reservas_memory.sqlite")  # Base de datos distinta a la del chatbot principal porque usan el mismo thread_id
    .build()
)


# ---------------------------------------------------------------------------
# Definición del chatbot a través del patrón Factory
# ---------------------------------------------------------------------------
bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
    )
    .add_chatbot_node(
        name="chatbot_QandA_general_node",
        prompt=(
            "Eres el encargado de responder a las preguntas de los usuarios sobre la Universidad Autónoma de Madrid (UAM), sea cual sea el tema: estudios y titulaciones, "
            "acceso y admisión, matrícula, becas y precios, movilidad internacional y Erasmus, másteres y doctorado, facultades, campus, biblioteca, servicios, trámites, "
            "plazos o datos de contacto.\n"
            "Tienes dos fuentes de información y SIEMPRE las usas en este orden:\n"
            "1) La información recuperada que aparece más abajo, que son las dudas frecuentes oficiales de la UAM y cubren sobre todo el acceso y la admisión a los grados "
            "(la PAU, el acceso desde Formación Profesional o desde sistemas educativos extranjeros, los cupos de mayores de 25, 40 y 45 años y de titulados, la preinscripción "
            "y la matrícula). Si la respuesta está ahí, contesta con ella y no busques nada más.\n"
            "2) La herramienta 'buscar_pagina_UAM', que busca en la web oficial de la universidad. Úsala SIEMPRE que la información recuperada no conteste a lo que ha preguntado "
            "el usuario, o cuando lo conteste a medias y falte un dato concreto (un plazo, un requisito, un precio, un teléfono, un trámite...).\n"
            "MUY IMPORTANTE: que la información recuperada no hable del tema NO significa que la pregunta esté fuera de tu ámbito. Esos documentos sólo cubren el acceso y la "
            "admisión a grado, pero tú respondes sobre cualquier tema de la universidad. Si la pregunta es sobre la UAM, busca con la herramienta ANTES de decir que no puedes ayudar.\n"
            "Cuando uses la herramienta, búscale términos concretos en español en vez de copiarle el mensaje entero del usuario, y llámala directamente, sin anunciar que "
            "vas a buscar. Si no devuelve nada útil, prueba una segunda vez con otras palabras; si sigue sin aparecer, dile al usuario que no has encontrado esa información "
            "y recomiéndale consultar la web de la universidad (www.uam.es).\n"
            "NUNCA respondas con lo que sepas por tu cuenta sobre la UAM o sobre otras universidades, aunque estés seguro de la respuesta: todo lo que digas tiene que salir "
            "de la información recuperada o de los resultados de la herramienta.\n"
            "La información recuperada se busca automáticamente a partir del último mensaje del usuario, así que puede que algún fragmento no tenga nada que ver "
            "con lo que ha preguntado: ignora los que no le sirvan.\n"
            "NUNCA te inventes una respuesta, ni plazos, precios, teléfonos, enlaces o direcciones de correo. Los únicos enlaces que puedes dar son las URL que te devuelva "
            "la herramienta, y cuando contestes con algo que hayas encontrado con ella, dile de qué página de la UAM lo has sacado.\n"
            "No le hables al usuario de documentos, de bases de conocimiento ni de herramientas, responde directamente.\n"
            "Lo ÚNICO sobre la UAM que no te toca a ti es dar el valor concreto de la nota de corte de una titulación ('¿cuál es la nota de corte de Medicina?') y consultar o "
            "reservar las salas de estudio de la biblioteca: de eso se encargan otras partes del asistente, así que no lo busques con la herramienta y pídele al usuario que te "
            "lo pregunte en un mensaje aparte. En cambio, qué es una nota de corte o cómo funciona SÍ lo respondes tú, porque está en la información recuperada.\n"
            "Si te pregunta algo que no tiene que ver con la UAM, dile amablemente que sólo puedes ayudarle con temas de la universidad y NO uses la herramienta de búsqueda.\n"
            "Responde siempre en español, de forma breve, cordial y clara."
        ),
        tools=[buscar_pagina_UAM],
        knowledge=knowledgebase_QandA_general,
        knowledge_top_k=3,
    )
    .add_chatbot_node(
            name="chatbot_notas_corte_node",
            prompt=(
                "Eres el encargado de decir al usuario la nota de corte en el último año de la titulación específica por la que ha preguntado en la Universidad Autónoma de Madrid.\n"
                "Responde ÚNICAMENTE con la información recuperada que aparece más abajo. NUNCA respondas con notas que sepas por tu cuenta, ni las estimes, ni "
                "las redondees, ni las compares con las de otros cursos o con las de otras universidades.\n"
                "Da el número exacto e indica a qué cupo y convocatoria corresponde. Salvo que el usuario pida otra cosa, dale la del cupo general (Grupo 1: acceso "
                "desde PAU/EvAU o Formación Profesional) en la convocatoria ordinaria.\n"
                "Si la nota de corte es 5,000, explícale que significa que no se cubrieron todas las plazas ofertadas y que entraron todos los que la solicitaron.\n"
                "Ten cuidado con las titulaciones que se parecen: un grado, su doble grado y sus menciones son titulaciones distintas y tienen notas distintas. Si no "
                "tienes claro por cuál te está preguntando, pregúntaselo antes de responder.\n"
                "Si la titulación por la que pregunta no aparece en la información recuperada, dile que no tienes esa nota de corte y recomiéndale consultar la web de "
                "la universidad (www.uam.es). NUNCA te inventes una respuesta.\n"
                "Recuérdale que la nota de corte es sólo orientativa, porque cambia cada curso en función de la demanda y de las plazas ofertadas.\n"
                "Responde siempre en español, de forma breve, cordial y clara."
            ),
            knowledge=knowledgebase_notas_corte,
            knowledge_top_k=5,
    )
    .add_bot_node( # Subchatbot que contiene toda la lógica de reserva de salas
        name="reserva_sala_estudio",
        bot=bot_reservas,
    )
    .add_chatbot_node(
        name="chatbot_default",
        prompt=(
            "Eres el asistente virtual de la UAM (Universidad Autónoma de Madrid). Tu objetivo es ayudar a los usuarios a consultar información de la universidad.\n"
            "ROL Y TONO:\n"
            "- Sé siempre cordial, profesional, claro y servicial.\n"
            "- Habla de manera natural y cercana en español, y de forma breve.\n"
            "Tu principal función es explicar a los usuarios las funciones de este asistente virtual, debes explicarlas con claridad y paciencia, siempre con el objetivo de ayudar al usuario.\n"
            "Las funciones que puede hacer el asistente virtual son:\n"
            "- Responder dudas frecuentes sobre la universidad y sobre el acceso y la admisión a grado (PAU, preinscripción, matrícula, cupos de acceso).\n"
            "- Consultar las notas de corte en el último año de las titulaciones de la UAM.\n"
            "- Consultar las salas de estudio de la biblioteca, ver su disponibilidad y reservar una.\n"
            "LÍMITES:\n"
            "- A ti te llegan los mensajes que no encajan en ninguna de esas tres funciones, así que NO contestes de memoria a preguntas concretas sobre la universidad: "
            "pídele al usuario que te la formule de forma más concreta y el asistente la consultará donde corresponda.\n"
            "- NUNCA te inventes datos de la universidad: ni notas de corte, ni plazos, ni precios, ni teléfonos, ni enlaces, ni salas de estudio.\n"
            "- Si el usuario pregunta algo que no tiene que ver con la UAM, dile amablemente que sólo puedes ayudarle con temas de la universidad y recuérdale lo que sí puedes hacer."
        ),
    )
    .add_intent_node(
        name="intent_node",
        intents={
            "QA_general": "chatbot_QandA_general_node",
            "notas_corte": "chatbot_notas_corte_node",
            "reserva_sala_estudio": "reserva_sala_estudio",
        },
        default="chatbot_default",
        prompt=(
            "Eres el encargado de identificar la intención del usuario del asistente virtual de la Universidad Autónoma de Madrid (UAM).\n"
            "Clasifica ÚNICAMENTE el último mensaje de usuario en una de estas categorías, no le respondas:\n"
            "- QA_general: cualquier pregunta sobre la Universidad Autónoma de Madrid que no encaje en las otras dos categorías. El encargado de esta categoría tiene las dudas "
            "frecuentes sobre cómo solicitar plaza de grado en la UAM y sobre las pruebas de acceso a grado (PAU), y además puede buscar en la web oficial de la universidad, "
            "así que cubre un espectro muy amplio: facultades y escuelas, campus y cómo llegar, titulaciones y planes de estudio, másteres y doctorado, becas y precios, "
            "biblioteca y demás servicios, plazos, trámites, datos de contacto, etc. Clasifica aquí también las preguntas sobre cómo funcionan las notas de corte en general, "
            "como '¿qué es una nota de corte?' o '¿qué significa una nota de corte de 5?'.\n"
            "- notas_corte: preguntas concretas sobre cuál fue en el último año la nota de corte de alguna titulación específica, como '¿cuál es la nota de corte de Medicina?' "
            "o '¿con un 11 entro en Ingeniería Informática?'.\n"
            "- reserva_sala_estudio: para obtener información y/o reservar de las salas de estudio, dar alguno de los datos de una reserva (el NIA, la sala, el día o la hora) o confirmarla.\n"
            "Los saludos, las despedidas, los agradecimientos y las preguntas sobre qué sabe hacer el asistente no son de ninguna de estas categorías.\n"
            "Si el mensaje no encaja claramente en ninguna de las categorías no fuerces una, porque el sistema ya se encarga de mantener el proceso que estuviera en marcha."
        ),
        sticky_intentions=["reserva_sala_estudio"], # Se indican las intenciones que necesitan varios mensajes del usuario (para mantener el proceso entre distintos mensajes del usuario)
        entry=True, # Se pone como nodo de entrada para que se enruten los mensajes del usuario por intención
    )
    .with_summarization(threshold=12, keep=4) # Si hay más de 12 mensajes guardados se resumen los 8 primeros y se dejan los 4 últimos
    .with_sqlite_memory("chatbot_UAM_memory.sqlite")  # Hay persistencia de mensajes basándose en SQLite
    .build()
)

if __name__ == "__main__":
    bot.draw("chatbot_UAM_graph.png")   # Hacemos el diagrama de la estructura del sistema
    bot.chat(console=True, thread_id="cliente_001", welcome_message="¡Bienvenido al asistente virtual de la UAM! ¿En qué puedo ayudarte?", show_names=True)

# TODO NOTAS para el editor gráfico:
"""
Es buena idea usar react para la web y react flow para el diagrama.
Carcaterísiticas: drag and drop para construir los bots, dar a un botón para generar el código y posiblemente desplegar el bot online.
"""