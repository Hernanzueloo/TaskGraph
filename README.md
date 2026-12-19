# TaskGraph

Este proyecto facilita el desarrollo de chatbots orientados a tareas basados en LLM. Está formado por dos herramientas:

- **TaskGraph**: librería de Python construida sobre [LangGraph](https://langchain-ai.github.io/langgraph/). El desarrollador define los nodos, las conexiones entre ellos, las herramientas que pueden utilizar y la estructura de su memoria compartida, y la librería genera el grafo de LangGraph.
- **TaskGraph Designer**: editor gráfico web para diseñar los chatbots dibujando su grafo. Se puede guardar el diseño, validarlo, probarlo desde una ventana de chat y generar código que se puede seguir modificando sin depender de él.

## Instalación

Se necesita Python 3.10 o superior. Desde la raíz del proyecto ejecuta lo siguiente:

```bash
python3 -m venv venv                # En Windows: python -m venv venv
source venv/bin/activate            # En Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Después, abre el archivo `.env` y sustituye `**********` por las API keys de los proveedores que vayas a usar:

```
OPENAI_API_KEY=**********
GROQ_API_KEY=**********
ANTHROPIC_API_KEY=**********
HUGGINGFACEHUB_API_TOKEN=**********    # Embeddings de Hugging Face
TAVILY_API_KEY=**********              # Búsqueda en internet
```

## TaskGraph Designer

Si usas Windows haz doble clic en `TaskGraph Designer.bat`, la primera vez se crea el entorno e instala las dependencias.

En otros sistemas operativos debes activar el entorno y ejecutar lo siguiente:

```bash
python "TaskGraph Designer/iniciar_server.py"
```

El editor se accede desde `http://127.0.0.1:8000`. Hay distintos ejemplos en `TaskGraph Designer/examples` que se pueden abrir desde el editor. Para poder ejecutar los chatbots, guarda el código generado en la carpeta `TaskGraph`.

### Tipos de nodo de la librería

| Método para añadirlo | Nodo |
|---|---|
| `add_chatbot_node` | Usa un LLM para responder mensajes. Puede usar herramientas. |
| `add_action_node` | Ejecuta una función de Python. |
| `add_intent_node` | Clasifica la intención del usuario y manda el mensaje al nodo correspondiente. |
| `add_bot_node` | Usa otro chatbot completo como nodo. |

### Herramientas de la librería

| Función para crearla | Herramienta |
|---|---|
| `tool_save` | Guarda en un campo de la memoria el valor que le pase el LLM. |
| `tool_set` | Guarda en un campo de la memoria un valor fijo. |
| `tool_sql` | Ejecuta un comando SQL en una base de datos SQLite. |
| `tool_search` | Busca información en internet. |
| `tool_custom` | Permite definir herramientas personalizadas. |

### Otras funcionalidades

- **Persistencia de conversaciones**: `with_sqlite_memory` guarda automáticamente las conversaciones en SQLite.
- **Resumen automático**: `with_summarization` resume los mensajes antiguos al llegar a una cantidad de mensajes en el historial.
- **RAG**: `KnowledgeBase` recupera los documentos relacionados con el mensaje y se pasan como parte del prompt al LLM.
- **Depuración**: `bot.state()`, `bot.history()` y `bot.summary()` consultan la memoria, y `bot.draw()` dibuja el grafo.

## Estructura del proyecto

```
├── TaskGraph/                                      Librería
│   ├── src/                                        Código de la librería
│   └── examples/                                   Chatbots de ejemplo
├── TaskGraph Designer/                             Editor gráfico
│   ├── src/                                        Código del editor
│   ├── examples/                                   Diseños de ejemplo
│   ├── dist/                                       Editor compilado que sirve server.py
│   ├── server.py                                   Servidor del editor y de la ventana de chat
│   └── iniciar_server.py                           Inicia el servidor y abre el editor
├── LangGraph_examples/                             Chatbots escritos con LangGraph
├── TFG_INF_Garcia_Hernando_Alejandro_26-27.pdf     Memoria del TFG
├── TaskGraph Designer.bat                          Inicia el editor en Windows
├── requirements.txt                                Dependencias de Python
└── .env                                            API keys de los proveedores
```