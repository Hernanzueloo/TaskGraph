// Tipos de nodo del lienzo y los componentes que los dibujan

import { Handle, Position } from '@xyflow/react';
import type { Node, NodeProps, NodeTypes } from '@xyflow/react';
import './Nodes.css';

// campo/valor para sets y resets
export type FieldValue = {
  field: string;
  value: string;
};

type ChatbotData = {
  name: string;
  prompt: string;
  tools: string[];            // ids en lugar de nombres
  parallelToolCalls: boolean; // false si dos tools pueden escribir el mismo campo (LangGraph lanzaría InvalidUpdateError)
  requiredFields: string[];
  sets: FieldValue[];
  knowledge: string;          // id de la base, '' si no tiene
  knowledgeTopK: number;
  clearIntent: string[];
};

export type Intent = {
  name: string;
  target: string;   // id del nodo destino
  sticky: boolean;
};

type IntentData = {
  name: string;
  prompt: string;
  intents: Intent[];
  default: string;
};

type ActionData = {
  name: string;
  action: string;         // cuerpo de la función Python que recibe el estado
  resets: FieldValue[];
  clearIntent: string[];
};

type BotData = {
  name: string;
  bot: string;            // nombre del proyecto del subchatbot
  clearIntent: string[];
};

// Node<datos, valor del campo type>
export type ChatbotNode = Node<ChatbotData, 'chatbot'>;
export type IntentNode = Node<IntentData, 'intent'>;
export type ActionNode = Node<ActionData, 'action'>;
export type BotNode = Node<BotData, 'bot'>;

export type CustomNode = ChatbotNode | IntentNode | ActionNode | BotNode;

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

function IntentNodo({ data }: NodeProps<IntentNode>) {
  return (
    <div className="nodo nodo-intent">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Intención</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} isConnectable={false} /> {/* Sus aristas salen de las intenciones */}
    </div>
  );
}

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

// Fuera de cualquier componente para que React Flow no reciba un objeto nuevo en cada render
export const nodeTypes: NodeTypes = {
  chatbot: ChatbotNodo,
  intent: IntentNodo,
  action: ActionNodo,
  bot: BotNodo,
};
