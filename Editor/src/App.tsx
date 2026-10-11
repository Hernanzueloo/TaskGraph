import { useState, useCallback } from 'react';
import { ReactFlow, Background, Controls, applyNodeChanges, applyEdgeChanges, addEdge } from '@xyflow/react';
import type { Node, Edge, OnNodesChange, OnEdgesChange, OnConnect } from '@xyflow/react';
import { nodeTypes } from './nodos.tsx';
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

export default function App() {
  // Estado del lienzo: React vuelve a dibujar la pantalla cada vez que cambia
  const [nodes, setNodes] = useState<Node[]>(nodosIniciales);
  const [edges, setEdges] = useState<Edge[]>(aristasIniciales);

  // React Flow avisa de lo que ha hecho el usuario y nosotros actualizamos el estado
  const onNodesChange: OnNodesChange = useCallback((cambios) => setNodes((nds) => applyNodeChanges(cambios, nds)), []);
  const onEdgesChange: OnEdgesChange = useCallback((cambios) => setEdges((eds) => applyEdgeChanges(cambios, eds)), []);
  const onConnect: OnConnect = useCallback((conexion) => setEdges((eds) => addEdge(conexion, eds)), []);

  console.log(edges); // Sirve para ver la lista de elementos en la consola del navegador

  return (
    <div style={{ width: '100vw', height: '100vh' }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        fitView={true}
      >
        <Controls />
      </ReactFlow>
    </div>
  );
}
