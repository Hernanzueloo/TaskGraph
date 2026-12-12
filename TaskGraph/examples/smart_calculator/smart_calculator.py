"""
El chatbot de LangGraph_examples/smart-calculator/smart-calculator.py hecho con TaskGraph.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])) # para poder importar src

from src import TaskBotBuilder, tool_save

guardar_operacion = tool_save(
    field="operacion",
    description="Guarda la operación que quiere hacer el usuario. Los únicos valores que puedes introducir son: 'suma', 'resta', 'multiplicacion' y 'division'.",
    name="guardar_operacion",
    type=str,
    options=["suma", "resta", "multiplicacion", "division"],
)

guardar_izquierdo = tool_save(
    field="izq",
    description="Guarda el primer número de la operación (el de la izquierda).",
    name="guardar_izquierdo",
    type=float,
)

guardar_derecho = tool_save(
    field="dcho",
    description="Guarda el segundo número de la operación (el de la derecha).",
    name="guardar_derecho",
    type=float,
)

def calcular_action(state):
    operacion = state["operacion"]
    izq = state["izq"]
    dcho = state["dcho"]

    if operacion == "suma":
        resultado = izq + dcho
    elif operacion == "resta":
        resultado = izq - dcho
    elif operacion == "multiplicacion":
        resultado = izq * dcho
    else:
        resultado = izq / dcho

    return f"El resultado es {resultado:g}"

# Se pasa al nodo "calcular" sólo cuando "pedir_datos" ha guardado los 3 datos
bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
    )
    .with_state("operacion", "izq", "dcho")
    .add_chatbot_node(
        name="pedir_datos",
        prompt=(
            "Eres un chatbot calculadora que ayuda a los usuarios a hacer operaciones aritméticas.\n"
            "Responde SOLO a mensajes relacionados con cálculos. No respondas a preguntas que no estén relacionadas.\n"
            "Es OBLIGATORIO saber la operación (suma, resta, multiplicacion o division), el primer número y el segundo número.\n"
            "Cuando sepas la operación usa la herramienta 'guardar_operacion' para almacenarla en el estado.\n"
            "Cuando sepas el primer número usa la herramienta 'guardar_izquierdo' para almacenarlo en el estado.\n"
            "Cuando sepas el segundo número usa la herramienta 'guardar_derecho' para almacenarlo en el estado.\n"
            "Si falta algún dato, pídeselo al usuario."
        ),
        tools=[guardar_operacion, guardar_izquierdo, guardar_derecho],
        required_fields=["operacion", "izq", "dcho"],
        goto="calcular",
        parallel_tool_calls=False, # para impedir llamar dos veces a la misma tool y que LangGraph lance InvalidUpdateError
        entry=True,
    )
    .add_action_node(
        name="calcular",
        action=calcular_action,
        resets={"operacion": None, "izq": None, "dcho": None}, # resetea los datos de la operación
    )
    .with_sqlite_memory("smart_calculator_memory.sqlite")
    .build()
)

if __name__ == "__main__":
    bot.draw("smart_calculator_graph.png")
    bot.chat(console=True, thread_id="usuario_sesion_001", welcome_message="¿Qué operación quieres hacer? Escribe 'salir' o 'exit' para terminar.\n")
