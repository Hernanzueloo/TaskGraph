"""
Construye un chatbot virtualmente igual al definido en photography.py.
la intención es demostrar que la librería taskbot también permite definir agentes de varios nodos de una manera mucho más sencilla y compacta (usa RAG).
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta Libreria para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_community.embeddings import FastEmbedEmbeddings

from src import KnowledgeBase, TaskBotBuilder, tool_save

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
# Para modificar el estado desde una tool se usan las tools de la librería

# Tools para pedir cita
guardar_name = tool_save(
    "name",
    "Guarda el nombre del cliente para poder pedir cita.",
    name="guardar_name",
)

guardar_phone_number = tool_save(
    "phone_number",
    "Guarda el número de teléfono del cliente para poder pedir cita.",
    name="guardar_phone_number",
)

guardar_email = tool_save(
    "email",
    "Guarda el email del cliente para poder pedir cita.",
    name="guardar_email",
)

guardar_date = tool_save(
    "date",
    "Guarda la fecha de la cita que quiere pedir el cliente.",
    name="guardar_date",
)

# Tools para estimar precio
guardar_media = tool_save(
    "media",
    "Guarda el medio de las obras de arte para la estimación de precio de la sesión. Los únicos valores aceptados en 'media' son: 'fotografía', 'video' y 'renderizado 3D'.",
    name="guardar_media",
    options=["fotografía", "video", "renderizado 3D"],
)

def validar_number_artworks(valor):
    """
    Comprueba que el número de obras de arte sea un entero estrictamente positivo.

    Args:
        valor (int): número de obras de arte.

    Returns:
        str: la cadena vacía si el valor es válido, un mensaje de error si no lo es.
    """
    if valor > 0:
        return ""
    return "Error porque 'number_artworks' no es un entero positivo."

guardar_number_artworks = tool_save(
    "number_artworks",
    "Guarda el número de las obras de arte para la estimación de precio de la sesión. El valor de 'number_artworks' debe ser un entero estrictamente positivo.",
    name="guardar_number_artworks",
    tipo=int,
    validator=validar_number_artworks,  # Función definida arriba que valida el valor antes de guardarlo
)

guardar_type_artworks = tool_save(
    "type_artworks",
    "Guarda el tipo de las obras de arte para la estimación de precio de la sesión. Los únicos valores aceptados en 'type_artworks' son: 'imagen', 'escultura' y 'ceramica'.",
    name="guardar_type_artworks",
    options=["imagen", "escultura", "ceramica"],
)

# ------------------------------------------------------
# Base de conocimiento con las FAQs (RAG)
# ------------------------------------------------------
# Almacenamos las FAQS en una estructura de datos vectorial + embedding
embeddings_model = FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2") #TODO cambiar a un modelo de OpenAI (de momento hago el embedding en local porque no tengo permiso para acceder a un embedding de OpenAI)

FAQs = KnowledgeBase(
    [
        "Pregunta: ¿Qué horario tenéis?\nRespuesta: Realizamos sesiones fotográficas artísticas tanto en exteriores como en nuestro estudio del SoHo. Estamos abiertos de lunes a viernes, de 9:00 a 17:00.",
        "Pregunta: ¿Dónde está la tienda?\nRespuesta: La tienda está en el SoHo, en el número 14 de Wooster Street.",
        "Pregunta: Habladme de vuestro portfolio, ¿en qué proyectos importantes habéis trabajado?\nRespuesta: Recientemente hemos trabajado en grandes proyectos de digitalización in situ para el Taller del Prado, en Madrid (España), y el Museo de Arte del Centro Cultural Eduardo León Jiménez, en Santiago (República Dominicana).",
        "Pregunta: ¿Cobráis por hora o por número de fotos?\nRespuesta: Cobramos 200 $ por hora.",
        "Pregunta: ¿En qué soportes trabajáis?\nRespuesta: Principalmente en fotografías, pero también en vídeo y en renderización virtual/3D.",
    ],
    embeddings_model,
) 

# ------------------------------------------------------
# Cálculo del precio de una sesión
# ------------------------------------------------------

def estimar_precio(state) -> str:
    """
    Función encargada de hacer la estimación de precios una vez toda la información ya se ha obtenido.

    Args:
        state (dict): estado del chatbot (memoria).

    Returns:
        str: mensaje con el precio estimado.
    """
    artwork_prices = {
        "escultura": 10,
        "imagen": 1,
        "ceramica": 5,
    }
    media_prices = {
        "fotografía": 50,
        "video": 200,
        "renderizado 3D": 290,
    }
    price = artwork_prices[state["type_artworks"]] * media_prices[state["media"]]

    return (
        f"El precio rondará los {state['number_artworks'] * price}€, pero puede depender de otros factores, como el tamaño de las obras."
    )

# ---------------------------------------------------------------------------
# Definición del chatbot a través del patrón Factory
# ---------------------------------------------------------------------------

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",  # Se puede pasar la API Key de forma explícita con api_key="...", si no, se coge del .env
    )
    .with_state( # TODO definir tipos de datos de los campos del state (o añadir una descripción para que un LLM lo valide)
        # Campos del flujo para reservar una cita
        "name",                     # nombre del cliente.
        "phone_number",             # número de teléfono del cliente.
        "email",                    # email del cliente.
        "date",                     # fecha de la cita.

        # Campos del flujo para estimar el precio de una sesión
        "media",                    # tipo de medio de las obras de arte.
        "number_artworks",          # número de obras de arte.
        "type_artworks",            # tipo de obras de arte.
    )
    .add_chatbot_node( # TODO pensar si tendría sentido añadir paths para agrupar los nodos
        "chatbot_node",
        prompt=(
            "Eres un chatbot de una tienda de fotografía llamad ArtClicks, especializada en fotografías para galerías de arte. \n"
            "La tienda también trabaja con otros productos como vídeo y renderizado 3D.\n"
            "Tu función es ayudar a los clientes a pedir cita para una sesión, dar estimaciones de precios y responder a problemas relacionados con la tienda.\n"
            "Si te saludan, da la bienvenida a la tienda, explica que estamos especializados en fotografías para galerías de arte y pregunta en qué puedes ayudar.\n\n"
        ),
        entry=True,
    )
    .add_chatbot_node(
        "chatbot_QandA_node",
        prompt=(
            "Eres el encargado de responder a las preguntas del cliente basándote ÚNICAMENTE en las FAQs recuperadas a continuación.\n"
            "NUNCA te inventes una respuesta. Si no la puedes responder con la información siguiente, di que no tienes esa información."
        ),
        knowledge=FAQs,
        knowledge_top_k=3,
    )
    .add_chatbot_node(
        "get_info_call_appointment",
        prompt=(
            "Eres el encargado de obtener toda la información necesaria para reservar una cita.\n"
            "Es OBLIGATORIO para hacer una reserva saber el nombre del cliente, número de teléfono del cliente, email del cliente y fecha de la cita.\n"
            "Cuando sepas el nombre del cliente usa la herramienta 'guardar_name' para almacenarlo en el estado.\n"
            "Cuando sepas el número de teléfono del cliente usa la herramienta 'guardar_phone_number' para almacenarlo en el estado.\n"
            "Cuando sepas el email del cliente usa la herramienta 'guardar_email' para almacenarlo en el estado.\n"
            "Cuando sepas la fecha en la que quiere tener la cita usa la herramienta 'guardar_date' para almacenarlo en el estado.\n"
        ),
        tools=[guardar_name, guardar_phone_number, guardar_email, guardar_date],
        required_fields=["name", "phone_number", "email", "date"],  # Mientras falte alguno, el intent router devuelve aquí al cliente sin preguntarle al LLM
        goto="create_call_appointment_node",
        parallel_tool_calls=False,  # Así el LLM no puede pedir dos herramientas a la vez (si dos escribieran el mismo campo, LangGraph lanzaría InvalidUpdateError)
    )
    .add_action_node(
        "create_call_appointment_node",
        action=lambda state: (
            f"Cita reservada para el '{state.get('date')}' para '{state.get('name')}'. "
            f"Se le mandará toda la información relacionada con la cita al teléfono '{state.get('phone_number')}' y al email '{state.get('email')}'."
        ),
        resets={"name": None, "phone_number": None, "email": None, "date": None},
    )
    .add_chatbot_node(
        "chatbot_session_details_node",
        prompt=(
            "Eres el encargado de obtener toda la información necesaria para estimar el precio de una sesión.\n"
            "Es OBLIGATORIO para estimar el precio de una sesión saber el tipo de medio, el número y tipo de obras de arte.\n"
            "Cuando sepas tipo de medio de las obras de arte usa la herramienta 'guardar_media' para almacenarlo en el estado.\n"
            "Cuando sepas el número de obras de arte usa la herramienta 'guardar_number_artworks' para almacenarlo en el estado.\n"
            "Cuando sepas el tipo de las obras de arte usa la herramienta 'guardar_type_artworks' para almacenarlo en el estado.\n"
        ),
        tools=[guardar_media, guardar_number_artworks, guardar_type_artworks],
        required_fields=["media", "number_artworks", "type_artworks"],  # Mientras falte alguno, el intent router devuelve aquí al cliente sin preguntarle al LLM
        goto="chatbot_estimate_price_node",
        parallel_tool_calls=False,
    )
    .add_action_node(
        "chatbot_estimate_price_node",
        action=estimar_precio,
        resets={"media": None, "number_artworks": None, "type_artworks": None},
    )
    .with_intent_router( # TODO poder hacer un intent router en medio del grafo
        intents={
            "QA": "chatbot_QandA_node",
            "appointment": "get_info_call_appointment",
            "price_estimate": "chatbot_session_details_node",
            "unknown": "chatbot_node",
        },
        prompt=(
            "Eres el encargado de identificar la intención de un cliente de ArtClicks, una tienda de fotografía "
            "especializada en fotografías para galerías de arte (también ofrece vídeo y renderizado 3D).\n"
            "Clasifica ÚNICAMENTE el último mensaje del cliente en una de estas categorías:\n"
            "- QA: pregunta general sobre la tienda (horarios, ubicación, portfolio, precios generales, soportes de trabajo, etc.).\n"
            "- appointment: quiere pedir, cambiar o cancelar una cita para una sesión.\n"
            "- price_estimate: quiere una estimación de precio para un trabajo concreto.\n"
            "- unknown: no encaja claramente en ninguna de las anteriores (saludos, mensajes ambiguos, etc.)."
        ),
        # Si el cliente había dejado un flujo a medias, la librería lo retoma sola sin volver a preguntarle al LLM
    )
    .with_sqlite_memory("photography_memory.sqlite")  # Hay persistencia de mensajes basándose en SQLite
    .build()
)

if __name__ == "__main__":
    bot.draw("photography_Libreria_graph.png") # Descomentar para generar el diagrama de la estructura del sistema
    bot.chat(
        console=True,
        thread_id="cliente_sesion_001",
        welcome_message=(
            "Bienvenido a ArtClicks, estamos especializados en fotografías para galerías de arte. "
            "¿Qué puedo hacer por ti?. Escribe 'salir' o 'exit' para terminar.\n"
        ),
    )
