"""
Construye un chatbot virtualmente igual al definido en pizza-shop.py.
la intención es demostrar que la librería taskbot también permite definir agentes de varios nodos de una manera mucho más sencilla y compacta.
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta Libreria para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import TaskBotBuilder, flag_tool, state_tool

# ------------------------------------------------------
# DEFINIMOS LAS TOOLS
# ------------------------------------------------------
# Para modificar el estado desde una tool se usan las tools de la librería

iniciar_pedido = flag_tool(
    "order",
    "Marca en el estado que el cliente quiere hacer un pedido de pizza. Llama a esta herramienta en cuanto el cliente exprese que quiere pedir una pizza.",
    "iniciar_pedido",
    True,
)

guardar_pizza_size = state_tool(
    "pizza_size",
    "Guarda el tamaño de la pizza que quiere el cliente para poder completar el pedido. Los tamaños válidos son: small, medium, big o huge.",
    name="guardar_pizza_size",
    options=["small", "medium", "big", "huge"], # Se controla que el LLM sólo pueda almacenar uno de estos valores
)

guardar_topping = state_tool(
    "topping",
    "Guarda el topping (ingrediente) que quiere el cliente en su pizza. Solo se admite UNO por pizza. Los toppings válidos son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.",
    name="guardar_topping",
    options=["queso", "champiñones", "pimiento", "jamón", "bacon", "pepperoni", "aceitunas", "maíz", "pollo"], # Se controla que el LLM sólo pueda almacenar uno de estos valores
)

guardar_drink = state_tool(
    "drink",
    "Guarda la bebida que quiere pedir el cliente. Las bebidas válidas son: Coca Cola, Sprite o agua.",
    name="guardar_drink",
    options=["Coca Cola", "Sprite", "agua"], # Se controla que el LLM sólo pueda almacenar uno de estos valores
)

# ------------------------------------------------------
# DEFINIMOS LOS MENSAJES DE LOS NODOS DE ACCIÓN
# ------------------------------------------------------
#Función que genera el mensaje del nodo place_order 
def mensaje_place_order(state):
    """Devuelve el resumen del pedido a partir de los campos del estado."""
    return (
        f"[PEDIDO] Pizza de tamaño '{state.get('pizza_size')}' con topping '{state.get('topping')}' "
        f"y bebida '{state.get('drink')}'."
    )

# ---------------------------------------------------------------------------
# Definición del chatbot a través del patrón Factory
# ---------------------------------------------------------------------------

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai", # Se puede pasar la API Key de forma explícita con api_key="...", si no, se coge del .env
    )
    .with_state(
        "order",        # Vale True si y sólo si el cliente está haciendo un pedido.
        "pizza_size",   # Indica el tamaño de la pizza del pedido que se está haciendo. Las opciones son small, medium, big o huge.
        "topping",      # Topping añadido a la pizza del pedido que se está haciendo (UNO por pizza). Las opciones son queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.
        "drink",        # Bebida del pedido que se está haciendo. Las opciones son Coca Cola, Sprite o agua.
    )
    .add_chatbot_node(
        "chatbot",
        prompt=(
            "Eres un chatbot de una pizzería y tu función es ayudar a los clientes a pedir pizzas y resolver dudas.\n"
            "Si preguntan por las horas de apertura, responde que está abierta todos los días de 13:00 a 23:30.\n"
            "Si te saludan, da la bienvenida a la pizzería, indica que eres el dueño y pregunta en qué puedes ayudar.\n\n"
            "En cuanto el cliente exprese que quiere hacer un pedido (por ejemplo 'quiero pedir una pizza'), llama a la herramienta 'iniciar_pedido'."
        ),
        tools=[iniciar_pedido],
        required_fields=["order"],  # Hasta que el campo order en el estado tenga un valor, el flujo de ejecución se queda en este nodo
        goto="chatbot_pizza_size",  # Nodo al que va cuando se completen los required_fields
        parallel_tool_calls=False,  # Sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError)
        entry=True,                 # Es el nodo por el que empieza el flujo
    )
    .add_chatbot_node(
        "chatbot_pizza_size",
        prompt=(
            "Eres el encargado de averiguar el tamaño de pizza que quiere un cliente que ya ha decidido hacer un pedido.\n"
            "Los tamaños válidos son: small, medium, big o huge.\n"
            "Si en la conversación el cliente ya ha mencionado el tamaño (aunque lo diga con otras palabras, como 'pequeña',"
            "'mediana', 'grande' o 'familiar'), llama a la herramienta 'guardar_pizza_size' con el tamaño correspondiente en inglés.\n"
            "Si todavía no lo ha dicho, pregúntale amablemente qué tamaño de pizza quiere."
        ),
        tools=[guardar_pizza_size],
        required_fields=["pizza_size"], # Hasta que el campo pizza_size en el estado tenga un valor, el flujo de ejecución se queda en este nodo
        goto="chatbot_topping",         # Nodo al que va cuando se completen los required_fields
        parallel_tool_calls=False,      # Sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError)
    )
    .add_chatbot_node(
        "chatbot_topping",
        prompt=(
            "Eres el encargado de averiguar el topping (ingrediente) que quiere el cliente en su pizza. Sólo se admite UNO por pizza.\n"
            "Los toppings válidos son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.\n"
            "Si en la conversación el cliente ya ha mencionado el topping (aunque lo diga con sinónimos o de forma distinta, como 'setas' para champiñones)"
            ", llama UNA SOLA VEZ a la herramienta 'guardar_topping' con el topping correspondiente.\n"
            "Si el cliente menciona más de un topping a la vez, NO llames a ninguna herramienta: explícale que solo se admite un topping por pizza y pídele que elija uno.\n"
            "Si todavía no ha elegido ninguno, pregúntale amablemente que qué topping quiere."
        ),
        tools=[guardar_topping],
        required_fields=["topping"],    # Hasta que el campo topping en el estado tenga un valor, el flujo de ejecución se queda en este nodo
        goto="chatbot_drink",           # Nodo al que va cuando se completen los required_fields
        parallel_tool_calls=False,      # Sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError)
    )
    .add_chatbot_node(
        "chatbot_drink",
        prompt=(
            "Eres el encargado de averiguar la bebida que quiere el cliente para acompañar su pedido.\n"
            "Las bebidas válidas son: Coca Cola, Sprite o agua.\n"
            "Si en la conversación el cliente ya ha mencionado la bebida, llama a la herramienta 'guardar_drink' con la "
            "bebida correspondiente.\n"
            "Si todavía no lo ha dicho, pregúntale amablemente qué bebida quiere."
        ),
        tools=[guardar_drink],
        required_fields=["drink"],  # Hasta que el campo drink en el estado tenga un valor, el flujo de ejecución se queda en este nodo
        goto="place_order",         # Nodo al que va cuando se completen los required_fields
        parallel_tool_calls=False,  # Sirve para que los modelos no hagan más de una llamada de @tool en un mismo mensaje (si en el mismo paso se trata de modificar la misma variable del State más de una ves, LangGraph lanza InvalidUpdateError)
    )
    .add_action_node(
        "place_order",
        message=mensaje_place_order,   # Función definida arriba que construye el mensaje a partir del estado
        resets={"order": False, "pizza_size": None, "topping": None, "drink": None}, # Campos del estado que se van a resetear al salir del nodo
    )
    .with_flow_router()                             # El mensaje del usuario se manda al primer nodo que le falten required_fields
    .with_sqlite_memory("pizza_shop_memory.sqlite") # Hay persistencia de mensajes basándose en SQLite
    .build()
)

if __name__ == "__main__":
    bot.draw("pizza-shop_Libreria_graph.png")   # Hacemos el diagrama de la estructura del sistema
    bot.chat(console=True, thread_id="cliente_sesion_001", welcome_message="Bienvenido a la pizzería. Escribe 'salir' o 'exit' para terminar.\n")
