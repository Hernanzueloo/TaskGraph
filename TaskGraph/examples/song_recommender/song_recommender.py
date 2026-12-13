"""
Chatbot song_recommender generado con TaskGraph Designer.
Este archivo tiene que estar en la carpeta TaskGraph para poder importar la librería.
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta TaskGraph para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import TaskBotBuilder, tool_save, tool_set, tool_sql, tool_search, tool_custom

guardar_idioma = tool_save(
    field="idioma",
    description="Guarda el idioma de las canciones que quiere el usuario. Los únicos valores que puedes introducir son: 'español', 'inglés' y 'francés'.",
    name="guardar_idioma",
    type=str,
    options=["español", "inglés", "francés"],
)

guardar_genero = tool_save(
    field="genero",
    description="Guarda el género de las canciones que quiere el usuario.",
    name="guardar_genero",
    type=str,
)

def recomendador_action(state):
    idioma = state["idioma"]
    genero = state["genero"].lower()
    
    if idioma == "español" and genero == "rock":
        recomendacion = "Feo, fuerte y formal y La chica de ayer"
    elif idioma == "inglés" and genero == "pop":
        recomendacion = "Sky full of stars y Yellow"
    else:
        return f"No conozco ninguna canción de {genero} en {idioma}"
    
    return f"Recomendando canciones de {genero} en {idioma}: {recomendacion}"

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
        temperature=0,
    )
    .with_state("genero", "idioma")
    .add_chatbot_node(
        name="pedir_datos",
        prompt="Eres parte de un chatbot que recomienda canciones a los usuarios. Responde SOLO a mensajes relacionados con la recomendación de canciones. No respondas a preguntas que no estén relacionadas. Es OBLIGATORIO saber el idioma (español, inglés o francés) y el género de las canciones.\nCuando sepas el idioma usa la herramienta 'guardar_idioma' para almacenarlo en el estado. Cuando sepas el género usa la herramienta 'guardar_genero' para almacenarlo en el estado. Si falta algún dato, pídeselo al usuario. Cuando no sepas que responder di \"¡Hola! Puedo recomendarte algo de música. Sólo tienes que decirme qué género musical te gusta y en qué idioma está la canción.\"",
        tools=[guardar_idioma, guardar_genero],
        required_fields=["genero","idioma"],
        goto="recomendador",
        parallel_tool_calls=False,
        entry=True,
    )
    .add_action_node(
        name="recomendador",
        action=recomendador_action,
        resets={"idioma": None, "genero": None},
    )
    .with_sqlite_memory("song_recommender_memory.sqlite")
    .build()
)

if __name__ == "__main__":
    bot.chat(console=True, welcome_message="¡Hola! ¿Cómo puedo ayudarte?")
