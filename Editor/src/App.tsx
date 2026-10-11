import { useState, useCallback } from 'react';
import type { DragEvent } from 'react';
import { ReactFlow, ReactFlowProvider, Controls, applyNodeChanges, applyEdgeChanges, addEdge, useReactFlow } from '@xyflow/react';
import type { Node, Edge, OnNodesChange, OnEdgesChange, OnConnect } from '@xyflow/react';
import { nodeTypes } from './nodos.tsx';
import BarraLateral from './ObjectsBar.tsx';
import '@xyflow/react/dist/style.css';

// Nodos iniciales sobre el lienzo
const nodosIniciales: Node[] = [
  { id: 'intent_node', type: 'intent', position: { x: 250, y: 0 }, data: { name: 'intent_node' } },
  { id: 'chatbot_QandA', type: 'chatbot', position: { x: 0, y: 150 }, data: { name: 'chatbot_QandA' } },
  { id: 'reserva_sala_estudio', type: 'bot', position: { x: 250, y: 150 }, data: { name: 'reserva_sala_estudio' } },
  { id: 'chatbot_default', type: 'chatbot', position: { x: 500, y: 150 }, data: { name: 'chatbot_default' } },
  { id: 'hacer_reserva', type: 'action', position: { x: 250, y: 300 }, data: { name: 'hacer_reserva' } },
];

// Aristas iniciales sobre el lienzo
const aristasIniciales: Edge[] = [
  { id: 'edge-intent_node-chatbot_QandA', source: 'intent_node', target: 'chatbot_QandA' },
  { id: 'edge-intent_node-reserva_sala_estudio', source: 'intent_node', target: 'reserva_sala_estudio' },
  { id: 'edge-intent_node-chatbot_default', source: 'intent_node', target: 'chatbot_default' },
];

// Función para generar IDs únicos
function idGenerator(tipo: string, nodos: Node[]): string {
  let i = 1;
  while (nodos.some((nodo) => nodo.id === `${tipo}_${i}`)) {
    i++;
  }
  return `${tipo}_${i}`;
}

function Editor() {
  // Estado del lienzo (React vuelve a dibujar la pantalla cada vez que cambia)
  const [nodes, setNodes] = useState<Node[]>(nodosIniciales);
  const [edges, setEdges] = useState<Edge[]>(aristasIniciales);

  // Convierte una posición de la pantalla en una posición del lienzo
  const reactflow = useReactFlow();
  const screenToFlowPosition = reactflow.screenToFlowPosition;

  // Actualización del estado cuando React Flow notifica de un cambio
  const onNodesChange: OnNodesChange = useCallback((cambios) => setNodes((nds) => applyNodeChanges(cambios, nds)), []);
  const onEdgesChange: OnEdgesChange = useCallback((cambios) => setEdges((eds) => applyEdgeChanges(cambios, eds)), []);
  const onConnect: OnConnect = useCallback((conexion) => setEdges((eds) => addEdge(conexion, eds)), []);

  // Indica que se puede soltar si se está encima del lienzo
  const onDragOver = useCallback((evento: DragEvent) => {
    evento.preventDefault();
    evento.dataTransfer.dropEffect = 'move';
  }, []);

  // Creación de un nodo nuevo al soltar un bloque sobre el lienzo
  const onDrop = useCallback((evento: DragEvent) => {
    evento.preventDefault();

    const tipo = evento.dataTransfer.getData('application/reactflow');
    if (!tipo) {
      return;
    }

    const posicion = screenToFlowPosition({ x: evento.clientX, y: evento.clientY });

    setNodes((nds) => {
      const nombre = idGenerator(tipo, nds);
      return [...nds, { id: nombre, type: tipo, position: posicion, data: { name: nombre } }];
    });
  }, [screenToFlowPosition]);

  return (
    <div style={{ display: 'flex', width: '100vw', height: '100vh' }}>
      <BarraLateral />
      <div style={{ flex: 1 }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onDragOver={onDragOver}
          onDrop={onDrop}
          fitView={true}
        >
          <Controls />
        </ReactFlow>
      </div>
    </div>
  );
}

// Se usa ReactFlowProvider porque useReactFlow  sólo funciona dentro de él
export default function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}
