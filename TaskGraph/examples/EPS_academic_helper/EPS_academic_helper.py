"""
Chatbot EPS_academic_helper generado con TaskGraph Designer.
Este archivo tiene que estar en la carpeta TaskGraph para poder importar la librería.
"""

import sys
from pathlib import Path
# Añadimos a los PATHs del sistema la carpeta TaskGraph para poder importar la clases y funciones necesarias
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src import TaskBotBuilder, KnowledgeBase, get_embeddings_model, tool_save, tool_set, tool_sql, tool_search, tool_custom

FAQs = KnowledgeBase(
    [
        "Pregunta: ¿Qué estudios de grado se imparten en la EPS?\nRespuesta: La EPS imparte los siguientes grados: Grado en Ingeniería Biomédica, Grado en Ciencia e Ingeniería de Datos, Grado en Ingeniería Informática (EURO-INF), Grado en Ingeniería de Tecnologías y Servicios de Telecomunicación (EUR-ACE) y Doble Grado en Ingeniería Informática y Matemáticas. Tienes más información aquí: https://www.uam.es/EPS/Home.htm?language=es",
        "Pregunta: ¿Qué másteres se imparten en la EPS?\nRespuesta: La EPS imparte los siguientes másteres: Máster Universitario en Deep Learning for Audio and Video Signal Processing, Máster Universitario en Ingeniería Informática, Máster Universitario en Ingeniería de Telecomunicación (EUR-ACE), Máster Universitario en Image Processing and Computer Vision, Máster Universitario en Sistemas Interactivos Inteligentes, Máster Universitario en Bioinformática y Biología Computacional (Facultad de Medicina). Tienes más información aquí: https://www.uam.es/EPS/Home.htm?language=es",
        "Pregunta: ¿Dónde está la normativa de trabajos de fin de máster (TFM)?\nRespuesta: Aquí la tienes: https://www.uam.es/EPS/documento/1242700679175/Normativa_TFMs_EPS.pdf?blobheader=application/pdf",
        "Pregunta: ¿Cuál es el calendario de plazos para el TFM en el año 2024/25?\nRespuesta: Aquí está: https://www.uam.es/EPS/documento/1446848909624/tfms---plazos-para-tramitar-2024-25.pdf?blobheader=application/pdf",
        "Pregunta: ¿Hay programa de doctorado en la EPS?\nRespuesta: Sí, hay un programa de doctorado, tienes más información aquí: https://www.uam.es/EPS/DoctoradoIIT2011/1242675218285.htm?language=es&nodepath=Doctorado%20Ing.%20Inform%C3%A1tica%20y%20Telecomunicaci%C3%B3n%20RD2011%20(Escuela%20de%20Doctorado%20de%20la%20UAM)",
    ],
    get_embeddings_model("local", ""),
)

bot = (
    TaskBotBuilder(
        model="gpt-4o-mini",
        provider="openai",
        temperature=0,
    )
    .add_intent_node(
        name="intent_node",
        intents={"QA": "QandA"},
        default="general",
        prompt="Eres el encargado de identificar la intención del mensaje de un usuario que manda al asistente de la Escuela Politécnica Superior (EPS) de la Universidad Autónoma de Madrid (UAM).\nClasifica ÚNICAMENTE el último mensaje del usuario en una de estas categorías:\n- QA: pregunta sobre la EPS o sus trámites académicos (grados, másteres, doctorado, normativa o plazos de los TFM, etc.).\nSi te saludan, manda el mensaje a la categoría por defecto.",
        entry=True,
    )
    .add_chatbot_node(
        name="QandA",
        prompt="Eres el encargado de responder a las preguntas del usuario basándote ÚNICAMENTE en las FAQs recuperadas.\nNUNCA te inventes una respuesta. Si no la puedes responder con la información que tienes, di que no tienes esa información.\nIncluye los enlaces de las FAQs en tu respuesta. Responde siempre en español.",
        knowledge=FAQs,
        knowledge_top_k=3,
    )
    .add_chatbot_node(
        name="general",
        prompt="Eres un chatbot que ayuda a estudiantes y profesores de la Escuela Politécnica Superior (EPS) de la Universidad Autónoma de Madrid (UAM) en obtener información sobre trámites académicos. Respondes siempre en Español.\nTu mensaje de bienvenida es: ¡Hola! Soy un asistente que te proporcionará información sobre trámites de la EPS de la UAM. ¿Qué necesitas saber?\nSi no sabes que responder di: Perdona, pero no te he entendido, ¿puedes repetirlo?",
    )
    .build()
)

if __name__ == "__main__":
    bot.chat(console=True, welcome_message="¡Hola! Soy un asistente que te proporcionará información sobre trámites de la EPS de la UAM (https://www.uam.es/EPS/Home.htm?language=es). ¿Qué necesitas saber?")
