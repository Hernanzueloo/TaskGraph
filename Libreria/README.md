# Libreria

Librería para construir chatbots simples orientados a tareas (LLM + tools + memoria con resumen automático + persistencia) usando el patrón Factory. Está construida sobre LangGraph.

## Estructura

**`src/`**: código de la librería.
- `builder.py`: en este archivo se define la clase TaskBotBuilder que sirve para construir un objeto de tipo TaskBot siguiendo el patrón Factory.
- `bot.py`: en este archivo se define la clase GraphState que sirve de memoria entre nodos, el nodo principal basado en un LLM con herramientas, un nodo para resumir la cantidad de mensajes, el nodo enrutador para saber haci donde dirigir el flujo de ejecución y la clase
pública TaskBot que representa al grafo compilado de LangGraph.
- `tools.py`: vuelve a exportar el decorador @tool de LangGraph para que el usuario lo pueda importar desde esta libreria personalizada
en lugar de tener que usar el de LangGraph (se puede hacer "from taskbot import tool").
- `debug.py`: define una herramienta que imprime la memoria almacenada en la estructura GraphState. En principio no se debería usar en el agente final, está pensada para ser usada durante el desarrollo para ayudar al programador a depurar.

**`examples/`**: ejemplo de uso.
- `crear_bd.py`: crea la base de datos sobre la que trabaja el agente definido en chatbot_restaurante.py.
- `chatbot_restaurante_Libreria.py`: construye un chatbot virtualmente igual al definido en chatbot_restaurante.py.
la intención es demostrar que la librería taskbot permite definir agentes simples de una manera mucho más sencilla y compacta.
- `monitor.py`: sirve para visualizar en contenido de una base de datos de SQLite en tiempo real (latencia de $segundos_latencia segundos).
Se pasa el nombre del archivo por parámetro. Por ejemplo: python3 monitor.py restaurante.db

## Entorno virtual (recomendado)

Para aislar las dependencias del proyecto del resto de tu sistema, se recomienda crear y activar un entorno virtual:

```
python -m venv venv         # Para crearlo
source venv/bin/activate    # Para activarlo
deactivate                  # Para desactivarlo
```

Una vez está activado el entorno verás `(venv)` al principio del prompt. En este estado instala las depencias.

Cada vez que quieras ejecutar el código, deberás activar el entorno.

## Dependencias

```
pip install langgraph langgraph-checkpoint-sqlite langchain-core langchain-groq python-dotenv typing_extensions
```

Si quieres usar OpenAI o Antrohopic como proveedor del LLM, sustituye `langchain-groq` por `langchain-openai` o `langchain-anthropic` respectivamente. Tambiñen recuerda que al inicializar un `TaskBotBuilder` debes poner `provider="openai"` o `provider="anthropic"`.

## Configuración

Crea un archivo `.env` en la raíz del proyecto (a la altura de Libreria) y añade tu API key.

Esto es lo que debes escribir en función de tu proveedor:

```
GROQ_API_KEY=tu_api_key
OPENAI_API_KEY=tu_api_key
ANTHROPIC_API_KEY=tu_api_key
```

## Cómo ejecutar el ejemplo (funciona igual para chatbot_restaurante.py)

```
cd Libreria/examples
python crear_bd.py                           # crea restaurante.db con datos de ejemplo
python chatbot_restaurante_Libreria.py       # chat por consola (escribe "salir" o "exit" para terminar)
```

Si quieres ver la base de datos en otra terminal:

```
cd Libreria/examples
python monitor.py restaurante.db
```