"""
El chatbot de LangGraph_examples/pizza-shop/pizza-shop.py hecho con TaskGraph.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])) # para poder importar src

from src import TaskBotBuilder, tool_save, tool_set

iniciar_pedido = tool_set(
    "order",
    "Marca en el estado que el cliente quiere hacer un pedido de pizza. Llama a esta herramienta en cuanto el cliente exprese que quiere pedir una pizza.",
    "iniciar_pedido",
    True,
)

guardar_pizza_size = tool_save(
    "pizza_size",
    "Guarda el tamaño de la pizza que quiere el cliente para poder completar el pedido. Los tamaños válidos son: small, medium, big o huge.",
    name="guardar_pizza_size",
    options=["small", "medium", "big", "huge"],
)

guardar_topping = tool_save(
    "topping",
    "Guarda el topping (ingrediente) que quiere el cliente en su pizza. Solo se admite UNO por pizza. Los toppings válidos son: queso, champiñones, pimiento, jamón, bacon, pepperoni, aceitunas, maíz o pollo.",
    name="guardar_topping",
    options=["queso", "champiñones", "pimiento", "jamón", "bacon", "pepperoni", "aceitunas", "maíz", "pollo"],
)

guardar_drink = tool_save(
    "drink",
    "Guarda la bebida que quiere pedir el cliente. Las bebidas válidas son: Coca Cola, Sprite o agua.",
    name="guardar_drink",
    options=["Coca Cola", "Sprite", "agua"],
)

def mensaje_place_order(state):
    return (
        f"[PEDIDO] Pizza de tamaño '{state.get('pizza_size')}' con topping '{state.get('topping')}' "
        f"y bebida '{state.get('drink')}'."
    )

# Cada nodo pide un dato y pasa al siguiente cuando lo tiene (tamaño -> topping -> bebida -> place_order).
bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
    )
    .with_state("order", "pizza_size", "topping", "drink")
    .add_chatbot_node(
        "chatbot",
        prompt=(
            "Eres un chatbot de una pizzería y tu función es ayudar a los clientes a pedir pizzas y resolver dudas.\n"
            "Si preguntan por las horas de apertura, responde que está abierta todos los días de 13:00 a 23:30.\n"
            "Si te saludan, da la bienvenida a la pizzería, indica que eres el dueño y pregunta en qué puedes ayudar.\n\n"
            "En cuanto el cliente exprese que quiere hacer un pedido (por ejemplo 'quiero pedir una pizza'), llama a la herramienta 'iniciar_pedido'."
        ),
        tools=[iniciar_pedido],
        required_fields=["order"],
        goto="chatbot_pizza_size",
        parallel_tool_calls=False, # para impedir llamar dos veces a la misma tool y que LangGraph lance InvalidUpdateError
        entry=True,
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
        required_fields=["pizza_size"],
        goto="chatbot_topping",
        parallel_tool_calls=False,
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
        required_fields=["topping"],
        goto="chatbot_drink",
        parallel_tool_calls=False,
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
        required_fields=["drink"],
        goto="place_order",
        parallel_tool_calls=False,
    )
    .add_action_node(
        "place_order",
        action=mensaje_place_order,
        resets={"order": None,"pizza_size": None, "topping": None, "drink": None}, # resetea los datos del pedido
    )
    .with_sqlite_memory("pizza_shop_memory.sqlite")
    .build()
)

if __name__ == "__main__":
    bot.draw("pizza-shop_TaskGraph_graph.png")
    bot.chat(console=True, thread_id="cliente_sesion_001", welcome_message="Bienvenido a la pizzería. Escribe 'salir' o 'exit' para terminar.\n")
