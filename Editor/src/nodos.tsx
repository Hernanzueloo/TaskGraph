import { Handle, Position } from '@xyflow/react';
import type { Node, NodeProps, NodeTypes } from '@xyflow/react';
import './nodos.css';

// Tipos de los nodos: Node<datos que guarda el nodo, nombre del tipo>
type ChatbotNode = Node<{ name: string }, 'chatbot'>;
type IntentNode = Node<{ name: string }, 'intent'>;
type ActionNode = Node<{ name: string }, 'action'>;
type BotNode = Node<{ name: string }, 'bot'>;

// Nodo resultado de add_chatbot_node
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

// Nodo resultado de add_intent_node
function IntentNodo({ data }: NodeProps<IntentNode>) {
  return (
    <div className="nodo nodo-intent">
      <Handle type="target" position={Position.Top} />
      <div className="nodo-tipo">Intención</div>
      <div className="nodo-nombre">{data.name}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

// Nodo resultado de add_action_node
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

// Nodo resultado de add_bot_node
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
export const nodeTypes: NodeTypes = {
  chatbot: ChatbotNodo,
  intent: IntentNodo,
  action: ActionNodo,
  bot: BotNodo,
};
