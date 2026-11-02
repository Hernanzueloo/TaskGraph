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
  tools: string[];            // id de las tools que puede usar el nodo
  parallelToolCalls: boolean; // Si vale False el LLM no podrá llamar a varias tools en un mismo mensaje (si dos escribieran el mismo campo a la vez LangGraph lanzaría un InvalidUpdateError)
  requiredFields: string[];   // Campos del estado que tienen que estar rellenos para que se pase el flujo de ejecución a goto
  sets: FieldValue[];         // Campos del estado en los que se guarda el valor dado al pasar por el nodo
  knowledge: string;          // id de la base de conocimiento (RAG) sobre la que responder
  knowledgeTopK: number;      // Número de líneas que se recuperan de la base de conocimiento (RAG)
  clearIntent: string[];      // id de los intent nodes de los que se borra la sticky intention al llegar al nodo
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
  intents: Intent[];      // Opciones de intención
  default: string;        // id del nodo al que se mandan los mensajes si el LLM no consigue identificar una intención de las dadas y no hay un sticky_intention guardado
};

// Datos de un nodo de acción
type ActionData = {
  name: string;           // Nombre del nodo dentro del grafo
  action: string;         // Función que recibe el estado, ejecuta la acción definida y devuelve el texto con el que responde el nodo
  resets: FieldValue[];   // Campos del estado que se deben modificar al salir del nodo
  clearIntent: string[];  // id de los intent nodes de los que se borra la sticky intention al llegar al nodo
};

// Datos de un nodo subchatbot
type BotData = {
  name: string;           // Nombre del nodo dentro del grafo
  bot: string;            // Nombre del proyecto del chatbot que actuará como nodo
  clearIntent: string[];  // id de los intent nodes de los que se borra la sticky intention al llegar al nodo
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
