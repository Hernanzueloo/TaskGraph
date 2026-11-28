"""
Chatbot bike_shop generado con TaskGraph Designer.
Este archivo tiene que estar en la carpeta TaskGraph para poder importar la librería.
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta TaskGraph para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src import TaskBotBuilder, KnowledgeBase, get_embeddings_model, tool_save, tool_set, tool_sql, tool_search, tool_custom

guardar_fecha = tool_save(
    field="fecha",
    description="Guarda la fecha de la cita.",
    name="guardar_fecha",
    type=str,
)

guardar_hora = tool_save(
    field="hora",
    description="Guarda la hora de la cita.",
    name="guardar_hora",
    type=str,
)

guardar_servicio = tool_save(
    field="servicio",
    description="Guarda el servicio que quiere el cliente. Los únicos valores que puedes introducir son: 'reparación' y 'revisión general'. Si el cliente lo escribe mal, tú debes escribirlo bien.",
    name="guardar_servicio",
    type=str,
    options=["reparación", "revisión general"],
)

bike_FAQs = KnowledgeBase(
    [
        "Pregunta: ¿Cuánto cuesta un neumático nuevo?\nRespuesta: 20€.",
        "Pregunta: ¿Cuánto cuesta una revisión general?\nRespuesta: 150€.",
        "Pregunta: ¿Cuánto cuesta un sillín nuevo?\nRespuesta: Entre 50€ y 100€.",
        "Pregunta: ¿Qué puedo hacer para cuidar mi bicicleta?\nRespuesta: Deberías limpiarla habitualmente, revisar la presión de los neumáticos y lubricar la cadena.",
    ],
    get_embeddings_model("local", ""),
)

def crear_cita_action(state):
    print("Cita guardada")
    return f"He reservado tu cita para el {state['fecha']} a las {state['hora']} para una {state['servicio']}. ¡Hasta la próxima!"

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
        temperature=0,
    )
    .with_state("fecha", "hora", "servicio")
    .add_intent_node(
        name="intent_node",
        intents={"QA": "QandA", "pedir_cita": "pedir_cita"},
        default="general",
        prompt="Eres el encargado de identificar la intención de un cliente de una tienda de bicicletas.\nClasifica ÚNICAMENTE el último mensaje del cliente en una de estas categorías:\n- QA: pregunta general sobre bicicletas (precios de neumáticos, puesta a punto, sillines o como cuidar la bicicleta).\n- pedir_cita: quiere pedir una cita o está dando datos de la cita (fecha, hora o servicio).\nLos saludos y las preguntas sobre el horario deben ir a la intención por defecto.",
        sticky_intentions=["pedir_cita"],
        entry=True,
    )
    .add_chatbot_node(
        name="QandA",
        prompt="Eres el encargado de responder a las preguntas del usuario basándote ÚNICAMENTE en las FAQs recuperadas.\nNUNCA te inventes una respuesta, si no la puedes responder con la información que tienes, di que no tienes esa información.",
        knowledge=bike_FAQs,
        knowledge_top_k=2,
    )
    .add_chatbot_node(
        name="pedir_cita",
        prompt="Eres el encargado de registrar las citas de una tienda de reparación de bicicletas.\nEs OBLIGATORIO saber la fecha de la cita, la hora de la cita y el servicio que quiere el cliente (reparación o revisión general).\nCuando sepas la fecha de la cita usa la herramienta 'guardar_fecha' para almacenarla en el estado.\nCuando sepas la hora de la cita usa la herramienta 'guardar_hora' para almacenarla en el estado.\nCuando sepas el servicio que quiere el cliente usa la herramienta 'guardar_servicio' para almacenarlo en el estado.\nSi falta algún dato, pídeselo al cliente.",
        tools=[guardar_fecha, guardar_hora, guardar_servicio],
        required_fields=["fecha","hora","servicio"],
        goto="crear_cita",
        parallel_tool_calls=False,
    )
    .add_action_node(
        name="crear_cita",
        action=crear_cita_action,
        resets={"fecha": None, "hora": None, "servicio": None},
        clear_intent=["intent_node"],
    )
    .add_chatbot_node(
        name="general",
        prompt="Eres un chatbot que ayuda a los clientes de una tienda de bicicletas. Eres el dueño de la tienda.\nSi te preguntan por el horario, responde que la tienda abre todos los días laborables de 9:00 a 17:30.\nSi te saludan, responde: 'Bienvenido a mi tienda de bicicletas. Soy el dueño y estaré encantado de ayudarte. ¿Qué puedo hacer por ti?'.\nSi el mensaje no tiene que ver con la tienda, responde: 'Lo siento, hay un poco de ruido en la tienda, ¿puedes repetirlo?'",
    )
    .build()
)

if __name__ == "__main__":
    bot.chat(console=True, welcome_message="Bienvenido a mi tienda de bicicletas. ¿Qué puedo hacer por ti?")
