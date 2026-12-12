"""
Chatbot gym generado con TaskGraph Designer.
Este archivo tiene que estar en la carpeta TaskGraph para poder importar la librería.
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta TaskGraph para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import TaskBotBuilder, KnowledgeBase, get_embeddings_model, tool_save, tool_set, tool_sql, tool_search, tool_custom

guardar_clase = tool_save(
    field="clase",
    description="Esta herramienta sirve para guardar el valor que pases como argumento en el campo clase del estado. Las únicas opciones posibles son pilates y calistenia.",
    name="guardar_clase",
    type=str,
    options=["pilates", "calistenia"],
)

guardar_dia = tool_save(
    field="dia",
    description="Esta herramienta sirve para guardar el valor que pases como argumento en el campo dia del estado.",
    name="guardar_dia",
    type=str,
)

info_gimnasio = KnowledgeBase(
    [
        "El gimnasio abre de lunes a viernes de 7:00 a 22:00 y los sábados de 9:00 a 14:00.",
        "La cuota mensual cuesta 35 € y la matrícula 20 €.",
        "Los domingos y festivos el gimnasio está cerrado.",
        "Las clases de pilates son los lunes y miércoles a las 18:00, y las de calistenia los martes y jueves a las 19:00.",
        "Cada clase dura 50 minutos y tienen 15 plazas.",
        "Las reservas se pueden cancelar gratuitamente con al menos 2 horas de antelación.",
        "El gimnasio tiene vestuarios, duchas, taquillas y piscina.",
        "Los menores de 16 años sólo pueden entrenar acompañados de un adulto.",
    ],
    get_embeddings_model("local", ""),
)

def confirmar_action(state):
    return f"Tu clase de {state['clase']} para el {state['dia']} está reservada. ¡Te esperamos!"

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
        temperature=0,
    )
    .with_state("clase", "dia")
    .add_intent_node(
        name="menu",
        intents={"reservar": "pedir_datos", "preguntar": "preguntas"},
        default="preguntas",
        prompt="Eres el encargado de identificar la intención del usuario.\nClasifica ÚNICAMENTE el último mensaje del usuario en una de las categorías disponibles.\nDebes distinguir si el usuario quiere reservar una clase o tiene una pregunta sobre el gimnasio.",
        entry=True,
    )
    .add_chatbot_node(
        name="pedir_datos",
        prompt="Eres parte del chatbot de un gimnasio, que permite hacer reservas de clase. Tu función es pedir al usuario el tipo de clase y el día que desea reservar. Cuando sepas el tipo de clase guárdalo con la herramienta guardar_clase y cuando sepas el día guárdalo con la herramienta guardar_dia.",
        tools=[guardar_clase, guardar_dia],
        required_fields=["clase","dia"],
        goto="confirmar",
        parallel_tool_calls=True,
    )
    .add_action_node(
        name="confirmar",
        action=confirmar_action,
        resets={"clase": None, "dia": None},
    )
    .add_chatbot_node(
        name="preguntas",
        prompt="Eres parte del chatbot de un gimnasio. Tu función es responder las preguntas del usuario con la información que se recupera de la base de conocimiento. No te inventes información, si no sabes algo, díselo al usuario. Sólo debes responder preguntas relacionadas con el gimnasio.",
        knowledge=info_gimnasio,
        knowledge_top_k=3,
    )
    .build()
)

if __name__ == "__main__":
    bot.chat(console=True, welcome_message="¡Hola! Soy el asistente del gimnasio. ¿En qué puedo ayudarte?")
