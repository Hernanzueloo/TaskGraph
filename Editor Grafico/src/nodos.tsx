/**
 * En este archivo se definen los tipos de nodo que se pueden poner en el lienzo.
 */

import { Handle, Position } from '@xyflow/react';
import type { Node, NodeProps, NodeTypes } from '@xyflow/react';
import './nodos.css';

// ------------------------------------------------------
// Definición de los datos que guarda cada nodo
// ------------------------------------------------------

// Datos de un nodo chatbot
// TODO añadir los fields que faltan al chatbot
type DatosChatbot = {
  name: string;     // Nombre del nodo dentro del grafo
  prompt: string;   // Prompt de sistema para el LLM del nodo
};

// Intención de un nodo de intención
export type Intencion = {
  name: string;     // Nombre de la intención
  target: string;   // id del nodo al que se envía el mensaje
  sticky: boolean;  // True si y sólo si la intención es una sticky_intention
};

// Datos de un nodo de intención
type DatosIntent = {
  name: string;           // Nombre del nodo dentro del grafo
  prompt: string;         // Prompt que explica su rol al LLM y cada categoría
  intents: Intencion[];   // Intenciones posibles
  default: string;        // id del nodo al que se envían los mensajes por defecto
};

// Diccionario de resets de un action_node
export type Reset = {
  field: string;    // Nombre del campo del estado
  value: string;    // Valor que se le asigna
};

// Datos de un nodo de acción
type DatosAction = {
  name: string;           // Nombre del nodo dentro del grafo
  action: string;         // Cuerpo de la función de acción
  resets: Reset[];        // Campos del estado que se resetean al salir del nodo
  clearIntent: string[];  // id de los intent_node en clear_intent
};

// Datos de un nodo subchatbot
// TODO añadir lógica de subchatbots
type DatosBot = {
  name: string;     // Nombre del nodo dentro del grafo
};

// ------------------------------------------------------
// Tipos de nodo
// ------------------------------------------------------

// Node<datos que guarda el nodo, valor del campo type>
export type ChatbotNode = Node<DatosChatbot, 'chatbot'>;
export type IntentNode = Node<DatosIntent, 'intent'>;
export type ActionNode = Node<DatosAction, 'action'>;
export type BotNode = Node<DatosBot, 'bot'>;

// Definición del tipo de dato que representa un nodo genérico
export type CustomNode = ChatbotNode | IntentNode | ActionNode | BotNode;

// ------------------------------------------------------
// Componentes que dibujan cada tipo de nodo
// ------------------------------------------------------

/**
 * Dibuja un nodo chatbot.
 *
 * Args:
 *     data: datos del nodo (React Flow se los pasa al componente).
 */
function ChatbotNodo({ data }: NodeProps<ChatbotNode>) {
  return (
    <div className="nodo nodo-chatbot">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Chatbot</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

/**
 * Dibuja un nodo de intención.
 *
 * Args:
 *     data: datos del nodo (React Flow se los pasa al componente).
 */
function IntentNodo({ data }: NodeProps<IntentNode>) {
  return (
    <div className="nodo nodo-intent">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Intención</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} isConnectable={false} /> {/* Se dibujan a partir de sus intenciones */}
    </div>
  );
}

/**
 * Dibuja un nodo de acción.
 *
 * Args:
 *     data: datos del nodo (React Flow se los pasa al componente).
 */
function ActionNodo({ data }: NodeProps<ActionNode>) {
  return (
    <div className="nodo nodo-action">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Acción</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

/**
 * Dibuja un nodo subchatbot.
 *
 * Args:
 *     data: datos del nodo (React Flow se los pasa al componente).
 */
function BotNodo({ data }: NodeProps<BotNode>) {
  return (
    <div className="nodo nodo-bot">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Subchatbot</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

// Diccionario para relacionar el campo "type" de un nodo con el componente que lo dibuja
export const nodeTypes: NodeTypes = { // Tiene que estar fuera de un componente para que no se cree un diccionario nuevo cada vez que se redibuja la pantalla
  chatbot: ChatbotNodo,
  intent: IntentNodo,
  action: ActionNodo,
  bot: BotNodo,
};
