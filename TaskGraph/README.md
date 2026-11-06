# TaskGraph

Librería para construir **chatbots orientados a tareas** siguiendo el patrón Factory. Está construida sobre [LangGraph](https://langchain-ai.github.io/langgraph/) y cuenta con LLM + herramientas + estado propio + memoria con resumen automático + persistencia.

Gracias a esta librería, construir un chatbot es tan sencillo como declarar sus nodos y la librería se encarga de construir el `StateGraph` con los nodos de herramientas, los enrutadores, resumen de la conversación y la persistencia.

```python
bot = (
    TaskBotBuilder(model="gpt-4o-mini", provider="openai")
      .with_state("campo", ...)           # Campos extra que debe memorizar
      .add_chatbot_node(...)              # Nodos basados en LLM
      .add_action_node(...)               # Nodos que ejecutan una función
      .add_intent_node(...)               # Enrutadores basados en intención
      .add_bot_node(...)                  # Nodos que contienen un subchatbot
      .with_summarization(...)            # Resumen automático
      .with_sqlite_memory(...)            # Persistencia de conversaciones
      .build()                            # Construir el chatbot
)
```

Para definir un chatbot hay que hacer lo siguiente: declarar las caracterísiticas generales del chatbot, los campos que debe memorizar y los nodos que lo conforman. En `examples/` se pueden ver cuatro chatbots completos y funcionales definidos de este modo.

## Índice

1. [Instalación y configuración](#instalación-y-configuración)
2. [Primer chatbot](#primer-chatbot)
3. [Cómo funciona por dentro](#cómo-funciona-por-dentro)
4. [Guía de uso](#guía-de-uso)
5. [Referencia de la API](#referencia-de-la-api)
6. [Estructura del proyecto](#estructura-del-proyecto)

---

## Instalación y configuración

### Entorno virtual (recomendado)

Para aislar las dependencias del proyecto del resto del sistema:

```bash
python -m venv venv         # Creación
source venv/bin/activate    # Activación
deactivate                  # Desactivación
```

### Dependencias

```bash
pip install langgraph langgraph-checkpoint-sqlite langchain-core langchain-groq python-dotenv typing_extensions
```

Para usar OpenAI o Anthropic como proveedor del LLM hay que sustituir `langchain-groq` por `langchain-openai` o `langchain-anthropic` respectivamente. Además, al inicializar un `TaskBotBuilder` hay que escribir `provider="groq"`, `provider="openai"` o `provider="anthropic"`.

Para usar RAG (la clase `KnowledgeBase`) hay que instalar el paquete del proveedor de embeddings que vayas a usar con `get_embeddings_model`:

```bash
pip install langchain-community fastembed   # provider="local" (embeddings calculados en local)
pip install langchain-openai                # provider="openai"
pip install langchain-huggingface           # provider="huggingface"
```

Y si quieres que un nodo pueda buscar en internet (se hace con `tool_search`) hay que instalar el paquete de Tavily:

```bash
pip install tavily-python
```

### API Key

Crea un archivo `.env` en la raíz del proyecto y añade tu API key de la siguiente manera:

```
GROQ_API_KEY=tu_api_key
OPENAI_API_KEY=tu_api_key
ANTHROPIC_API_KEY=tu_api_key
HUGGINGFACEHUB_API_TOKEN=tu_api_key    # Si se usan los embeddings de Hugging Face
TAVILY_API_KEY=tu_api_key              # Si se usa la búsqueda en internet con tool_search
```

Si lo prefieres, puedes pasar la API KEY del LLM explícitamente: `TaskBotBuilder(model="...", api_key="...")`.
 
### Importar la librería

Todos los scripts que usen la librería y estén fuera de `TaskGraph/src` tienen que añadir `TaskGraph` al `sys.path` (como se hace en los ejemplos):

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # Añade la carpeta TaskGraph

from src import TaskBotBuilder, KnowledgeBase, get_embeddings_model, tool, tool_save, tool_set, tool_sql, tool_search, tool_custom
```

---

## Primer chatbot

El código inferior crea un chatbot completo. Esta compuesto por un nodo con su prompt y sus herramientas, resumen automático de la conversación y persistencia en disco (es la versión recortada del bot definido en `TaskGraph/examples/chatbot_restaurante_TaskGraph.py`.

```python
from src import TaskBotBuilder, tool

@tool
def consultar_disponibilidad(fecha: str, hora: str) -> str:
    """Consulta en la BBDD si hay mesas libres en una fecha y hora específicas."""
    ...

bot = (
    TaskBotBuilder(model="openai/gpt-oss-120b", provider="groq")
    .add_chatbot_node(
        name="chatbot",
        prompt="Eres el asistente virtual oficial de reservas del restaurante.",
        tools=[consultar_disponibilidad],
    )
    .with_summarization(threshold=6, keep=2)    # Resume cuando hay más de 6 mensajes y deja los 2 últimos
    .with_sqlite_memory("chat_memory.sqlite")   # Persistencia de mensajes basándose en SQLite
    .build()
)

bot.chat(console=True, thread_id="cliente_sesion_001")
```

---

## Cómo funciona por dentro

Un `TaskBot` es un grafo de LangGraph que se monta usando `build()` a partir de los nodos declarados. Cada mensaje del usuario es un turno de ejecución: el mensaje entra en el grafo por el enrutador de entrada, va pasando de nodo en nodo y termina cuando un nodo ya no tiene a dónde saltar.

```mermaid
flowchart TD
    U([Mensaje del usuario]) --> R{Enrutador de entrada}
    R --> C[Nodo chatbot]
    R --> A[Nodo de acción<br/>o subchatbot]
    R --> I[Nodo de intención]

    I --> IR{Enrutador de intención}
    IR -->|intención detectada,<br/>proceso guardado<br/>o default| X[Siguiente nodo]

    C --> FR{Enrutador de salida}
    A --> FR
    FR -->|el LLM ha pedido<br/>una herramienta| T[_tools_nombreDelNodo]
    T --> C
    FR -->|campos completos<br/>y hay goto| X
    FR -->|más de threshold<br/>mensajes| S[_summarize]
    FR -->|si no| E([Fin del turno])
    S --> E
```

`Siguiente nodo` es el nodo al que se haya conectado el nodo que acaba de finalizar: se ejecuta en el mismo turno de ejecución, al terminar se vuelve a decidir por donde continuar, igual que con el primero. De este modo, en un mismo turno se recorren varios nodos encadenados (por ejemplo, el nodo de intención que decide a con qué nodo continuar el turno, el nodo chatbot que recoge el último dato y el nodo de acción que hace la reserva).

### Los componentes

| Componentes | Explicación |
|---|---|
| **Estado** | La memoria compartida entre nodos, una por `thread_id`. Siempre contiene `messages` y `summary`, más los campos declarados con `with_state` y los campos privados de los nodos de intención (`_intencion_<nodo>` y `_proceso_<nodo>`). |
| **Nodos** | Los pasos por los que pasa el chatbot en cada turno de ejecución. Pueden estar basados en LLMs y hablar con el usuario (`add_chatbot_node`), ejecutar una función (`add_action_node`), decidir como seguirá el flujo de ejecución según la intención del usuario (`add_intent_node`) o continuar con otro chatbot completo (`add_bot_node`). |
| **Nodos internos** | Los que crea la librería: `_tools_<nodo>` que ejecuta la herramientas del nodo chatbot y `_summarize` que resume la conversación. |
| **Enrutador de entrada** | Decide en qué nodo entra el nuevo mensaje del usuario. |
| **Enrutador de salida** | Decide qué pasa al terminar un nodo chatbot, de acción o de subchatbot: ejecutar una herramienta, saltar al `goto`, resumir o terminar el turno. |
| **Enrutador de intención** | Enruta el turno de ejecución en función de la intención que acaba de clasificar un nodo de intención. |

Los enrutadores y los nodos internos se crean automáticamente al llamar a `build()`.

### El enrutador de entrada

Arranca en el nodo de entrada, el marcado con `entry=True` (si no se marca ninguno, el primero declarado), y avanza por los `goto` mientras el nodo en el que está sea un nodo chatbot con `required_fields` y `goto` y tenga todos esos campos rellenos. El mensaje entra en el primer nodo en el que se detiene, que es uno que:

- es un nodo chatbot sin `required_fields`, sin `goto` o con algún campo de `required_fields` vacío.
- es un nodo de acción, de intención o de subchatbot (porque no tienen `required_fields`).

Si el nodo de entrada es un enrutador de intención, todos los mensajes del usuario se clasifican antes de llegar a ningún otro nodo.

### Qué hace cada nodo

- **Nodo chatbot.** Construye el prompt de sistema con el `prompt` que se le ha dado, los documentos recuperados de la base de conocimiento, el resumen acumulado y el historial. Su respuesta se añade a la conversación, aplica sus `sets` y vacía el proceso guardado de los nodos de intención de su `clear_intent`.
- **`_tools_<nodo>`.** Ejecuta las herramientas que ha pedido el LLM y devuelve la ejecución al nodo chatbot que las pidió, que vuelve a llamar al LLM ya con los resultados.
- **Nodo de acción.** Ejecuta la función definida en `action`, aplica sus `resets` y su `clear_intent` y, si la función devuelve texto lo añade a la conversación como respuesta.
- **Nodo de intención.** Clasifica el último mensaje del usuario con un LLM, y usa los 4 últimos mensajes de la conversación y el proceso en curso como contexto, guarda en el estado la intención detectada y actualiza el proceso guardado si fuese una de `sticky_intentions`. No añade ningún mensaje a la conversación.
- **Nodo subchatbot.** Aplica su `clear_intent` y le pasa el último mensaje del usuario al `TaskBot` interno con el mismo `thread_id`. El subchatbot hace su turno completo en su propio grafo y estado, su respuesta se añade a la conversación del principal.
- **`_summarize`.** Resume los mensajes más antiguos en `summary`, los borra del historial dejando los `keep` últimos y termina el turno.

### Tras terminar cada nodo

Al terminar un **nodo chatbot**, el enrutador de salida decide **en este orden**:

1. Si el LLM ha pedido una herramienta, se ejecuta en `_tools_<nodo>` y se vuelve al mismo nodo.
2. Si ya están rellenos todos los campos de `required_fields`, se salta al nodo `goto`.
3. Si toca resumir (hay más de `threshold` mensajes), se pasa por el nodo `_summarize`.
4. Si no, el turno termina y se espera al siguiente mensaje del usuario.

Los **nodos de acción y de subchatbot** saltan al `goto` si tienen, y si no, se resume si toca y termina el turno.

Un **nodo de intención** nunca termina el turno. El enrutador de intención manda siempre la ejecución al nodo de la intención detectada, si el LLM no ha identificado ninguna al del proceso guardado, y si no hay ninguno guardado el de `default`.

**Sólo se ve el último mensaje del turno.** `chat()` devuelve la respuesta del último nodo que ha devuelto un mensaje, y es lo que ve el usuario.

---

## Guía de uso

### El estado (`with_state`)

`with_state(*campos)` declara los campos que el chatbot necesita recordar además de los mensajes. Empiezan vacíos y tanto las herramientas, como los `sets` de los nodos chatbot y los `resets` de los nodos de acción modifican su valor.

Se declara el nombre del campo y acepta todo tipo de datos:

```python
.with_state("order", "pizza_size", "topping", "drink")
```

Además de los campos declarados por el usuario, la memoria cuenta con `messages` y `summary`:

| Campo | Tipo | Descripción |
|---|---|---|
| `messages` | `list` | Guarda el historial de la conversación. Cada mensaje nuevo se añade al final (lo hace el reductor `add_messages` de LangGraph). |
| `summary` | `str` | Guarda el resumen acumulado de los mensajes que ya se han borrado del historial. Lo escribe el nodo `_summarize`, así que sólo se usa si has llamado a `with_summarization`. |

Los nombres `messages`, `summary` y los que empiezan por `_` están reservados, y si se declaran con `with_state`, lanza `ValueError`.


**Funcionamiento interno** 

Por cada nodo de intención la librería añade un campo privado `_intencion_<nombre del nodo>` con la intención con la que se ha clasificado el último mensaje, y si el nodo declara `sticky_intentions`, se declara otro llamado `_proceso_<nombre del nodo>` con el proceso que tiene en curso. Aparecen en `bot.state(thread_id)`, pero se gestionan solos: los escribe el nodo de intención al clasificar, y `_proceso_<nombre del nodo>` se vacía cuando el usuario pide salir del proceso o al pasar por un nodo que lo incluya en su `clear_intent`.

Se puede consultar lo que hay guardado en esos campos mediante la función `action` de un nodo de acción, pues recibe el estado como argumento, o con `bot.state(thread_id)`, que devuelve un diccionario con todo lo que el chatbot recuerda de esa conversación (los mensajes, el resumen y estos campos).

### Nodos chatbot (`add_chatbot_node`)

Es el nodo que habla con el usuario apoyándose en un LLM. Esto se hace mándandole en cada turno un prompt al modelo con el mensaje de sistema, el historial de mensajes, y si los hay, el resumen acumulado y los documentos recuperados de la base de conocimiento.

```python
.add_chatbot_node(
    "get_info_call_appointment",
    prompt="Eres el encargado de obtener toda la información necesaria para reservar una cita...",
    tools=[guardar_name, guardar_phone_number, guardar_email, guardar_date],
    required_fields=["name", "phone_number", "email", "date"],
    goto="create_call_appointment_node",
    parallel_tool_calls=False,
)
```

- **`required_fields`** son los campos que ese nodo tiene que rellenar, y **`goto`** el nodo por el que continúa el flujo de ejecución cuando ya lo están. Si falta alguno, el turno finaliza.
- **`sets`** son los campos a los que se les asigna un valor al pasar por el nodo, sin que el LLM llame a ninguna herramienta.
- **`entry=True`** marca el nodo por el que empieza el flujo de ejecución. Si no se marca ninguno, empezará por el primero que se declaró.
- **El nombre de un nodo no puede empezar por `_`.** Ese prefijo está reservado para los nodos internos que se crean automáticamente: `_summarize` (resume la conversación) y `_tools_<nodo>` (ejecuta las herramientas de cada nodo chatbot), además de `__start__` y `__end__` que son de LangGraph.
- **El nombre de un nodo tiene que ser único.** Si declaras dos nodos con el mismo nombre, el segundo sustituye al primero.

### Nodos de acción (`add_action_node`)

Es un nodo que no usa el LLM: ejecuta la función que se le pasa en `action` (recibe el estado) y modifica campos con `resets={campo: valor}`. Devuelve el mensaje que se añadirá a la conversación (si devuelve una cadena vacía no se añade ningún mensaje).

```python
def estimar_precio(state) -> str:
    price = artwork_prices[state["type_artworks"]] * media_prices[state["media"]]
    return f"El precio rondará los {state['number_artworks'] * price}€."

.add_action_node(
    "chatbot_estimate_price_node",
    action=estimar_precio,
    resets={"media": None, "number_artworks": None, "type_artworks": None},
)
```

### Herramientas

La siguiente tabla recoge las formas de definir herramientas para un nodo:

| Forma | Para qué |
|---|---|
| `tool_save(...)` | Crea una herramienta que guarda en el estado el valor que le pase el LLM. |
| `tool_set(...)` | Crea una herramienta sin argumentos que guarda un valor fijo un campo del estado. |
| `tool_sql(...)` | Crea una herramienta que ejecuta un comando SQL en una base de datos SQLite. |
| `tool_search(...)` | Crea una herramienta que busca información en internet con Tavily. |
| `tool_custom(...)` | Convierte una función definida por el usuario en herramienta. Puede leer el estado y guardar en él lo que devuelva. |

```python
from src import tool, tool_save, tool_set

@tool
def consultar_disponibilidad(fecha: str, hora: str) -> str:
    """Consulta en la BBDD si hay mesas libres en una fecha y hora específicas."""
    ...

iniciar_pedido = tool_set(
    "order",
    "Marca que el cliente quiere hacer un pedido. Llámala en cuanto el cliente diga que quiere pedir una pizza.",
    name="iniciar_pedido",
)

guardar_pizza_size = tool_save(
    "pizza_size",
    "Guarda el tamaño de la pizza. Los tamaños válidos son: small, medium, big o huge.",
    name="guardar_pizza_size",
    options=["small", "medium", "big", "huge"],   # El LLM sólo puede guardar uno de estos valores
)

def validar_number_artworks(valor):
    if valor > 0:
        return ""                   # Cadena vacía = valor válido
    return "Error: 'number_artworks' no es un entero positivo."   # Texto = error que ve el LLM

guardar_number_artworks = tool_save(
    "number_artworks",
    "Guarda el número de obras de arte. Debe ser un entero estrictamente positivo.",
    name="guardar_number_artworks",
    tipo=int,
    validator=validar_number_artworks,
)
```

Detalles importantes:

- `description` es la única información que recibe el LLM para decidir cuándo usarlas.
- Si el valor pasado por el LLM no es válido, ya sea porque se ha usado `options` o un `validator`, la herramienta no escribe nada y devuelve un mensaje de error que el modelo puede leer y arreglar su error.
- Si el valor se ha guardado con éxito, se manda el mensaje `Se ha guardado que 'campo' es valor.`
- Si las herramientas de un nodo escriben en el estado se debe poner `parallel_tool_calls=False`. Esto se debe a que si dos herramientas escribieran el mismo campo a la vez, LangGraph lanzaría un `InvalidUpdateError`.
- La herramienta `tool_sql` devuelve el resultado de la consulta sin procesarlo. Si el comando es un `SELECT` devuelve el resultado íntegro, y el resto de comandos cuántas filas se han visto afectadas.
- Cada herramienta ejecuta un único comando de tipo `SELECT`, `INSERT`, `UPDATE` o `DELETE`.
- Si hay algún error al ejecutar una `tool_sql`, una `tool_search` o una `tool_custom`, la herramienta devuelve un mensaje de error en lugar de parar la conversación.
- `tool_search` devuelve el título, enlace y fragmento relevante de cada página, y separa unas de otras con una línea en blanco, igual que la `KnowledgeBase`:
- Con `include_domains` la búsqueda de una `tool_search` se limita a los dominios que le pases.
- Para usar `tool_search` se necesita el paquete `tavily-python` y la API Key en `TAVILY_API_KEY`.
- Cada búsqueda `tool_search` gasta un crédito de Tavily y es una llamada por red, así que es bastante más lenta que una `tool_sql` contra SQLite.
- Si se declara una `tool_custom` y la función declara un parámetro llamado `state`, recibe el estado entero.
- Los parámetros de la función usada para definir una `tool_custom` tienen que estar tipados, esto se debe a que se manda el tipo de dato al LLM para que sepa qué escribir.
- Si se declara un `field` al definir una `tool_custom`, lo que devuelva la función se guarda en ese campo del estado. Si no se declara un `field`, se guarda como mensaje lo que devuelva la función.

### Enrutamiento de mensajes

**Enrutado de entrada:** los mensajes del usuario entran por el primer nodo del flujo que todavía tenga algo que rellenar: se empieza en el nodo de entrada y se va siguiendo el camino de `required_fields` y `goto` hasta encontrar uno con algo pendiente.

**Enrutado de intención:** mediante un LLM se clasifica la intención del mensaje y se manda la ejecución al nodo correspondiente. Las intenciones se declaran como `{intención: nodo}` y se explica en el `prompt` cada categoría al LLM. Se puede poner en cualquier punto del grafo: como nodo de entrada, para clasificar el mensaje del usuario antes de que llegue a ningún otro nodo, o en mitad de un flujo, como el `goto` de otro nodo, para abrir varios caminos a partir de ahí. `add_intent_node`

```python
.add_intent_node(
    "intent_node",
    intents={
        "QA": "chatbot_QandA_node",
        "appointment": "get_info_call_appointment",
        "price_estimate": "chatbot_session_details_node",
    },
    default="chatbot_node",  # Aquí van los mensajes que no encajan en ninguna intención
    prompt=(
        "Clasifica ÚNICAMENTE el último mensaje del cliente en una de estas categorías:\n"
        "- QA: pregunta general sobre la tienda (horarios, ubicación, portfolio ...).\n"
        "- appointment: quiere pedir, cambiar o cancelar una cita.\n"
        "- price_estimate: quiere una estimación de precio para un trabajo concreto."
    ),
    sticky_intentions=["appointment", "price_estimate"],  # Flujos de varios mensajes, así no se pierden por el camino
    entry=True,  # Al ser el nodo de entrada, todos los mensajes del usuario se clasifican por intención
)
```

El clasificador usa salida estructurada, así que el LLM sólo puede responder con una de las intenciones declaradas o con la categoría interna para los mensajes que no encajan en ninguna de ellas. Si la llamada al LLM falla, el mensaje se mandará al nodo por defecto.

Lo que se clasifica es **el último mensaje del usuario**, pero para entenderlo se le pasan al LLM como contexto los 4 últimos mensajes de la conversación (del usuario y del asistente, sin las llamadas a herramientas) y, si hay un proceso `sticky_intentions` en curso, cuál es. También, se pueden definir intenciones como `sticky_intentions` para guardar un proceso que necesite múltiples mensajes (el enrutador clasifica con esa intención los mensajes en los que no se identifique la intención en lugar de ir al nodo por defecto).

Las último intención definida como `sticky_intentions` se recuerda hasta que la conversación pasa por un nodo que incluya el nombre del nodo de intención en su `clear_intent`, sirve para que los nodos de acción que cierran el flujo marquen el proceso como terminado. Se pueden poner en nodos chatbot, de acción y de subchatbot.

```python
.add_action_node(
    "create_call_appointment_node",
    action=lambda state: f"Cita reservada para el '{state.get('date')}'.",
    resets={"name": None, "phone_number": None, "email": None, "date": None},
    clear_intent=["intent_node"],   # La cita ya está hecha: se cierra el proceso del nodo de intención
)
```

### Nodos subchatbot (`add_bot_node`)

Un `TaskBot` ya construido se puede usar como un nodo más de otro chatbot. Esto permite encapsular un flujo entero (con sus propios nodos, campos, herramientas y resumen) y reutilizarlo.

```python
bot_reservas = (
    TaskBotBuilder(model="gpt-4o-mini", provider="openai")
    .with_state("NIA", "id_sala", "dia", "hora_inicio", "hora_fin", "reserva_confirmada")
    .add_chatbot_node(...)
    .add_chatbot_node(...)
    .add_action_node(...)
    .with_sqlite_memory("chatbot_UAM_reservas_memory.sqlite")   # Archivo distinto al del chatbot principal
    .build()
)

bot = (
    TaskBotBuilder(model="gpt-4o-mini", provider="openai")
    ...
    .add_bot_node(
        name="reserva_sala_estudio",
        bot=bot_reservas,
    )
    .add_intent_node(
        "intent_node",
        intents={..., "reserva_sala_estudio": "reserva_sala_estudio"},
        default="chatbot_default",
        sticky_intentions=["reserva_sala_estudio"],
        entry=True,
    )
    .build()
)
```

Detalles del funcionamiento:

- Al llegar al nodo, se le pasa al subchatbot el último mensaje del usuario, el subchatbot hace su turno completo con sus propios nodos y su respuesta se añade a la conversación del chatbot principal
- El subchatbot no puede leer ni escribir los campos del principal, ni viceversa.
- El subchatbot usa el mismo `thread_id` que el principal, así que cada conversación del principal tiene la suya en el subchatbot. Por eso, si los dos usan `with_sqlite_memory`, **tienen que guardar en archivos distintos**.
- Un nodo subchatbot no tiene `required_fields`.

### Respuestas con RAG

Para que un nodo responda basándose en una información almacenada en un archivo de texto, se le pasa una `KnowledgeBase`. En cada turno se buscan los documentos más parecidos a lo que ha preguntado el cliente y se añaden al final del prompt del nodo. Los documentos se pueden escribir directamente en una lista o leerse de un archivo de texto.

```python
from src import KnowledgeBase, get_embeddings_model

# El modelo de embeddings se construye aparte y se le pasa a la base de conocimiento (es obligatorio)
embeddings = get_embeddings_model("local")

FAQs = KnowledgeBase(
    [
        "Pregunta: ¿Qué horario tenéis?\nRespuesta: Estamos abiertos de lunes a viernes, de 9:00 a 17:00.",
        "Pregunta: ¿Dónde está la tienda?\nRespuesta: En el SoHo, en el número 14 de Wooster Street.",
    ],
    embeddings,
)

.add_chatbot_node(
    "chatbot_QandA",
    prompt="Responde basándote ÚNICAMENTE en las FAQs recuperadas. NUNCA te inventes una respuesta.",
    knowledge=FAQs,
    knowledge_top_k=3,
)
```

La `KnowledgeBase` no trae ningún modelo de embeddings, hay que construirlo aparte y pasárselo como argumento. Se puede construir uno con la función `get_embeddings_model(provider, model)`, que devuelve uno ya montado y acepta tres proveedores (el modelo se le pasa en el segundo parámetro):

| `provider` | Modelo por defecto | Necesita |
|---|---|---|
| `"openai"` *(por defecto)* | `text-embedding-3-small` | `OPENAI_API_KEY` en el entorno |
| `"local"` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | -- |
| `"huggingface"` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | `HUGGINGFACEHUB_API_TOKEN` en el entorno |

Un mismo modelo se puede compartir entre varias bases de conocimiento, porque cada `KnowledgeBase` guarda en memoria su propia base de datos vectorizada y los documentos no se mezclan.

**Leyendo los documentos de un archivo**

Si en lugar de la lista se le pasa el `Path` de un archivo de texto, la `KnowledgeBase` lo lee y lo divide en documentos separándolos por las líneas en blanco:

`faqs.txt`:

```text
Pregunta: ¿Qué horario tenéis?
Respuesta: Estamos abiertos de lunes a viernes, de 9:00 a 17:00.

Pregunta: ¿Dónde está la tienda?
Respuesta: En el SoHo, en el número 14 de Wooster Street.
```

```python
from pathlib import Path

FAQs = KnowledgeBase(Path("faqs.txt"), embeddings)
```

### Resumen y persistencia

**`with_summarization(threshold, keep)`** activa el resumen automático. Cuando al terminar un turno hay más de `threshold` mensajes en memoria, el nodo `_summarize` manda los más antiguos al LLM, guarda el texto resultante en el campo `summary` y borra del historial los mensajes resumidos, dejando los `keep` últimos. Ese resumen se le añade al prompt de los nodos chatbot en los turnos siguientes.

```python
.with_summarization(threshold=6, keep=2)   # Con más de 6 mensajes, resume y deja los 2 últimos
```

**`with_sqlite_memory(db_path)`** guarda las conversaciones en un archivo SQLite, de forma que se recuperan al volver a ejecutar el script. Si no se llama, se usa memoria en RAM y todo se pierde al cerrar el proceso.

```python
.with_sqlite_memory("chat_memory.sqlite")
```

Cada conversación se identifica con un `thread_id`, que se pasa en `chat()` y en los métodos de consulta. Dos `thread_id` distintos son dos conversaciones independientes, con su propio historial, su propio resumen y sus propios campos de estado.

```python
bot.chat("Hola", thread_id="cliente_001")
bot.chat("Hola", thread_id="cliente_002")   # Conversación distinta, no comparten nada

bot.history("cliente_001")   # Mensajes guardados
bot.summary("cliente_001")   # Resumen acumulado
bot.state("cliente_001")     # Memoria completa: mensajes, resumen y campos extra
```

### Herramientas para desarrolladores

**Ver el grafo.** `bot.draw("grafo.png")` genera un PNG con la estructura del chatbot (usa el servicio online de Mermaid, así que necesita conexión a internet).

**Ver la memoria desde la conversación.** `src/debug.py` define la herramienta `revisar_memoria`, que imprime el resumen acumulado y los mensajes que hay en memoria activa. Se añade como una herramienta más a un nodo y luego el usuario puede pedirle al bot que le enseñe su estado interno. Está pensada sólo para desarrollo, no para el agente final:

```python
from src.debug import revisar_memoria

.add_chatbot_node(
    "chatbot",
    prompt="...",
    tools=[consultar_disponibilidad, revisar_memoria],
)
```

**Ver qué nodo responde.** En modo consola, `bot.chat(console=True, show_names=True)` muestra delante de cada respuesta el nombre del nodo que la ha generado:

```
Bot: [chatbot_pizza_size] ¿De qué tamaño quieres la pizza?
```

---

## Referencia de la API

### `TaskBotBuilder`

Constructor:

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `model` | `str \| BaseChatModel` | *(obligatorio)* | Nombre del modelo o una instancia de LangChain ya construida (en ese caso se ignoran los demás parámetros). |
| `provider` | `str` | `"groq"` | Proveedor del LLM: `"groq"`, `"openai"` o `"anthropic"`. |
| `api_key` | `str` | `""` | Si se deja vacía se busca en las variables de entorno / `.env`. |
| `temperature` | `float` | `0.0` | Creatividad del LLM. |

Métodos (se pueden encadenan):

| Método | Para qué sirve |
|---|---|
| `with_state(*campos)` | Declara los campos extra de la memoria. |
| `add_chatbot_node(name, prompt, ...)` | Añade un nodo que habla con el usuario a través del LLM. |
| `add_action_node(name, action, ...)` | Añade un nodo que ejecuta una acción a partir del estado y modifica campos. |
| `add_intent_node(name, intents, ...)` | Añade un nodo que reparte el flujo entre varios nodos según la intención del usuario. |
| `add_bot_node(name, bot, ...)` | Añade como nodo otro `TaskBot` ya construido. |
| `with_summarization(threshold, keep)` | Resume la conversación cuando se acumulan mensajes. |
| `with_sqlite_memory(db_path)` | Guarda la conversación en disco con SQLite. |
| `build()` | Valida la definición y devuelve el `TaskBot` ya montado. |

**`add_chatbot_node(...)`**

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `name` | `str` | *(obligatorio)* | Nombre del nodo dentro del grafo. Debe ser único y no puede empezar por `_`. |
| `prompt` | `str` | *(obligatorio)* | Prompt de sistema del LLM de ese nodo. |
| `tools` | `List[BaseTool]` | `[]` | Herramientas que puede usar el nodo. |
| `required_fields` | `List[str]` | `[]` | Campos que tienen que estar rellenos para pasar el turno a `goto`. |
| `goto` | `str` | `""` | Nodo al que se pasa el turno cuando `required_fields` está completo. |
| `sets` | `Dict[str, Any]` | `{}` | Campos que se escriben por el hecho de pasar por el nodo. |
| `knowledge` | `KnowledgeBase` | `None` | Base de conocimiento (RAG) sobre la que responder. |
| `knowledge_top_k` | `int` | `3` | Número de documentos que se recuperan de la base de conocimiento. |
| `parallel_tool_calls` | `bool` | `True` | Con `False`, el LLM no puede pedir varias herramientas en un mismo mensaje. |
| `clear_intent` | `List[str]` | `[]` | Nodos de intención cuyo proceso `sticky_intentions` se borra al pasar por el nodo. |
| `entry` | `bool` | `False` | Marca el nodo como nodo de entrada. |

**`add_action_node(...)`**

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `name` | `str` | *(obligatorio)* | Nombre del nodo dentro del grafo. |
| `action` | `Callable[[dict], str]` | `lambda state: ""` | Función que recibe el estado, ejecuta la acción del nodo y devuelve el texto con el que responde. |
| `resets` | `Dict[str, Any]` | `{}` | Campos del estado que se modifican al salir del nodo. |
| `goto` | `str` | `""` | Nodo al que se pasa el turno al terminar. |
| `clear_intent` | `List[str]` | `[]` | Nodos de intención cuyo proceso `sticky_intentions` se borra al pasar por el nodo. |
| `entry` | `bool` | `False` | Marca el nodo como nodo de entrada. |

**`add_intent_node(...)`**

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `name` | `str` | *(obligatorio)* | Nombre del nodo dentro del grafo. |
| `intents` | `Dict[str, str]` | *(obligatorio)* | Opciones en formato `{intención: nodo}`. |
| `default` | `str` | *(obligatorio)* | Nodo al que van los mensajes que no encajan en ninguna intención y no continúan ningún proceso `sticky_intentions`. |
| `prompt` | `str` | Prompt genérico de clasificación | Explica al LLM su papel y qué significa cada categoría. |
| `sticky_intentions` | `List[str]` | `[]` | Intenciones que el nodo recuerda en su campo privado del estado para clasificar con ellas los mensajes en los que no identifique la intención. |
| `entry` | `bool` | `False` | Marca el nodo como nodo de entrada. |

**`add_bot_node(...)`**

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `name` | `str` | *(obligatorio)* | Nombre del nodo dentro del grafo. |
| `bot` | `TaskBot` | *(obligatorio)* | Chatbot ya construido que recibe el último mensaje del usuario y responde. |
| `goto` | `str` | `""` | Nodo al que se pasa el turno tras recibir la respuesta del subchatbot. |
| `clear_intent` | `List[str]` | `[]` | Nodos de intención cuyo proceso `sticky_intentions` se borra al pasar por el nodo. |
| `entry` | `bool` | `False` | Marca el nodo como nodo de entrada. |

**`with_summarization(threshold=x, keep=y)`** y **`with_sqlite_memory(db_path="chat_memory.sqlite")`**.

### `TaskBot`

| Método | Para qué sirve |
|---|---|
| `chat(message, thread_id)` | Devuelve la respuesta a un único mensaje. |
| `chat(console=True, thread_id, welcome_message)` | Abre una conversación por consola. |
| `history(thread_id)` | Mensajes guardados de la sesión. |
| `summary(thread_id)` | Resumen guardado de la sesión. |
| `state(thread_id)` | Memoria completa de la sesión (mensajes, resumen y campos extra). |
| `draw(output_path)` | Crea el diagrama de la estructura del sistema en un PNG. |
| `close()` | Cierra la conexión con la base de datos de la memoria. |

`chat(...)` tiene dos modos:

| Parámetro | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `message` | `str` | `""` | Mensaje del usuario (modo mensaje puntual). |
| `thread_id` | `str` | `"default"` | Identifica la sesión / conversación. |
| `console` | `bool` | `False` | Activa el modo consola. |
| `welcome_message` | `str` | `"Chatbot conectado.\n"` | Mensaje de bienvenida en modo consola. |
| `exit_words` | `List[str]` | `["salir", "exit"]` | Palabras para salir el modo consola. |
| `show_names` | `bool` | `False` | En modo consola, muestra el nombre del nodo que responde. |

- **Modo mensaje puntual** (`message` con texto y `console=False`): devuelve la respuesta del bot como `str` (la cadena vacía si el turno termina sin respuesta del bot, por ejemplo en un nodo de acción cuya `action` devuelve `""`).
- **Modo consola** (`console=True`, o `message` vacío): abre un bucle de conversación por terminal y devuelve la cadena vacía al salir.

### Herramientas y conocimiento

| Función | Firma |
|---|---|
| `tool_save` | `tool_save(field, description, name, tipo=str, options=[], validator=None)` |
| `tool_set` | `tool_set(field, description, name, value=True)` |
| `tool_sql` | `tool_sql(database, query, variables, description, name, rows=x)`, donde `database` es el `Path` del archivo SQLite |
| `tool_search` | `tool_search(description, name, max_results=3, include_domains=[])` |
| `tool_custom` | `tool_custom(func, description, name, field="")`, donde `func` es una función con todos sus parámetros tipados |
| `KnowledgeBase` | `KnowledgeBase(documents, embeddings)`, donde `documents` es una `List[str]` o el `Path` del archivo, y `.search(query, top_k=x)` |
| `get_embeddings_model` | `get_embeddings_model(provider="openai", model="")`, con `provider` en `"openai"`, `"local"` o `"huggingface"` |
| `revisar_memoria` | Herramienta de depuración, en `src.debug`. |

---

## Estructura del proyecto

**`src/`**: código de la librería.

| Archivo | Contenido |
|---|---|
| `builder.py` | Clase `TaskBotBuilder`, que construye un `TaskBot` siguiendo el patrón Factory: registra los nodos, valida la definición y monta el grafo de LangGraph. |
| `bot.py` | Clase pública `TaskBot`, que representa el grafo compilado y es con la que interactúa el usuario final de la librería. |
| `__init__.py` | Punto de entrada público de la librería: exporta `TaskBot`, `TaskBotBuilder`, `KnowledgeBase`, `get_embeddings_model` y las fábricas de herramientas. |
| `state.py` | Función que construye la estructura que sirve de memoria entre nodos: los mensajes, su resumen, los campos extra que necesite cada chatbot y los campos privados de los nodos de intención. |
| `nodes.py` | Tipos de nodo (`ChatbotNode`, `ActionNode`, `IntentNode` y `BotNode`), las fábricas que construyen el nodo real que se añade al grafo y el nodo de resumen. |
| `routers.py` | Funciones que deciden por dónde continúa la ejecución del grafo, tanto al entrar un mensaje como al terminar un nodo chatbot, de acción o de subchatbot, o un nodo de intención (según la intención que haya guardado en el estado). |
| `tools.py` | Añade las fábricas `tool_save` y `tool_set` para crear herramientas que escriben en el estado, `tool_sql` para las que ejecutan un comando SQL, `tool_search` para las que buscan en internet y `tool_custom` para convertir en herramienta una función del usuario. |
| `knowledge.py` | Función `get_embeddings_model`, que construye el modelo de embeddings, y clase `KnowledgeBase`, que guarda un conjunto de documentos, escritos en una lista o leídos de un archivo de texto, en una estructura vectorial para recuperar los más parecidos a la pregunta del cliente (la parte de recuperación del RAG). |
| `debug.py` | Herramienta `revisar_memoria`, que imprime la memoria almacenada en el estado del chatbot. Pensada para desarrollo, no para el agente final. |

**`examples/`**: ejemplos de uso.

| Archivo | Contenido |
|---|---|
| `crear_restaurante_DB.py` | Crea `restaurante.db` con datos de ejemplo, la base de datos sobre la que trabaja el chatbot del restaurante. |
| `chatbot_restaurante_TaskGraph.py` | Chatbot de reservas con tres herramientas que usan SQLite (dos `tool_sql` y una `tool_custom`), búsqueda en internet con `tool_search` y resumen automático de la conversación. Equivale al definido en `chatbot_restaurante.py` (versión sin librería), con la búsqueda en internet añadida. |
| `pizza-shop_TaskGraph.py` | Chatbot que va completando un pedido paso a paso, con un nodo de acción final. Equivale al de `Recreaciones Taskyto/pizza-shop.py`. |
| `photography_TaskGraph.py` | Chatbot con varios flujos, un nodo de intención de entrada (`add_intent_node`) y un nodo que responde con RAG. Equivale al de `Recreaciones Taskyto/photography.py`. |
| `photography_FAQs.txt` | Las FAQs sobre las que responde ese chatbot, una por párrafo. Es el archivo que carga su `KnowledgeBase`. |
| `chatbot_UAM.py` | Asistente de la UAM, el ejemplo más completo: un nodo de intención de entrada que reparte entre tres nodos chatbot (dos de ellos con RAG sobre bases de conocimiento distintas y uno con búsqueda en internet) y un nodo subchatbot (`add_bot_node`) con el flujo de reserva de salas de estudio, que tiene su propio estado, dos nodos chatbot (recogida de datos y confirmación) y un nodo de acción que hace la reserva. |
| `crear_BD_biblioteca_UAM_DB.py` | Crea `UAM_biblioteca.db` con los alumnos, las salas de estudio y las reservas sobre las que trabaja el asistente de la UAM. |
| `UAM_FAQs.txt` | Dudas frecuentes de la UAM sobre acceso y admisión a grado. Es una de las dos `KnowledgeBase` de ese chatbot. |
| `UAM_notas_corte.txt` | Notas de corte de todas las titulaciones de la UAM del último curso. Es la otra `KnowledgeBase`. |
| `monitor.py` | Visualiza el contenido de una base de datos SQLite en tiempo real (se refresca cada 3 segundos). Se le pasa el archivo por parámetro. |

Todos los ejemplos usan OpenAI (`OPENAI_API_KEY`). Además, `chatbot_restaurante_TaskGraph.py` y `chatbot_UAM.py` buscan en internet (`TAVILY_API_KEY`), y `photography_TaskGraph.py` y `chatbot_UAM.py` calculan los embeddings con Hugging Face (`HUGGINGFACEHUB_API_TOKEN` y `langchain-huggingface`).

Para visualizar la base de datos mientras el bot trabaja, se puede ejecutar lo siguiente en otra terminal:

```bash
cd TaskGraph/examples
python monitor.py restaurante.db
```

Los chatbots dejan su conversación en su propio archivo `.sqlite` dentro de `examples/`, así que si se vuelven a ejecutar siguen por donde se quedaron.