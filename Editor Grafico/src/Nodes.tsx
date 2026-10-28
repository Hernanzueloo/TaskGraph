/**
 * En este archivo se definen los tipos de nodo que se pueden poner en el lienzo.
 */

import { Handle, Position } from '@xyflow/react';
import type { Node, NodeProps, NodeTypes } from '@xyflow/react';
import './Nodes.css';

// ------------------------------------------------------
// Definición de los datos que guarda cada nodo
// ------------------------------------------------------

// Diccionario de los campos extra del estado
export type FieldValue = {
  field: string;    // Nombre del campo del estado
  value: string;    // Valor que se le asigna
};

// Datos de un nodo chatbot
type ChatbotData = {
  name: string;               // Nombre del nodo dentro del grafo
  prompt: string;             // Prompt de sistema para el LLM del nodo
  tools: string[];            // id de las herramientas del chatbot
  parallelToolCalls: boolean; // True si y sólo si el LLM puede llamar a varias herramientas en un mismo mensaje
  requiredFields: string[];   // Campos del estado que tienen que estar rellenos para pasar al goto
  sets: FieldValue[];         // Asignaciones a campos del estado al pasar por el nodo
  knowledge: string;          // id de la base de conocimiento
  knowledgeTopK: number;      // Número de documentos que se recuperan de la base
  clearIntent: string[];      // id de los intent_node en clear_intent
};

// Intención de un nodo de intención
export type Intent = {
  name: string;     // Nombre de la intención
  target: string;   // id del nodo al que se envía el mensaje
  sticky: boolean;  // True si y sólo si la intención es una sticky_intention
};

// Datos de un nodo de intención
type IntentData = {
  name: string;           // Nombre del nodo dentro del grafo
  prompt: string;         // Prompt que explica su rol al LLM y cada categoría
  intents: Intent[];      // Intenciones posibles
  default: string;        // id del nodo al que se envían los mensajes por defecto
};

// Datos de un nodo de acción
type ActionData = {
  name: string;           // Nombre del nodo dentro del grafo
  action: string;         // Cuerpo de la función de acción
  resets: FieldValue[];   // Campos del estado que se resetean al salir del nodo
  clearIntent: string[];  // id de los intent_node en clear_intent
};

// Datos de un nodo subchatbot
type BotData = {
  name: string;           // Nombre del nodo dentro del grafo
  bot: string;            // Nombre del proyecto del subchatbot
  clearIntent: string[];  // id de los intent_node en clear_intent
};

// ------------------------------------------------------
// Tipos de nodo
// ------------------------------------------------------

// Node<datos que guarda el nodo, valor del campo type>
export type ChatbotNode = Node<ChatbotData, 'chatbot'>;
export type IntentNode = Node<IntentData, 'intent'>;
export type ActionNode = Node<ActionData, 'action'>;
export type BotNode = Node<BotData, 'bot'>;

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
      <div className="nodo-tipo">Chatbot node</div>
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
