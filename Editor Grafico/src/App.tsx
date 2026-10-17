/**
 * En este archivo se define el componente principal del editor, divide la pantalla en tres partes:
 * - Barra lateral (izquierda): bloques que se arrastran al lienzo para crear nodos (LeftPanel.tsx).
 * - Lienzo (centro): nodos y aristas del bot, dibujados con React Flow.
 * - Panel (derecha): configuración del bot (RightPanelBot.tsx) o propiedades del nodo seleccionado (RightPanelNode.tsx).
 *
 * Aquí se guarda todo el estado del editor (nodos, aristas y configuración del bot).
 */

// TODO lógica de generación de código
// TODO lógica de guardar el proyecto
// TODO pensar manera de hablar con el chatbot en la web
import { useState, useCallback } from 'react';
import type { DragEvent, ReactElement } from 'react';
import { ReactFlow, ReactFlowProvider, Controls, MarkerType, applyNodeChanges, applyEdgeChanges, addEdge, useReactFlow } from '@xyflow/react';
import type { Edge, DefaultEdgeOptions, NodeOrigin, OnNodesChange, OnNodesDelete, OnEdgesChange, OnConnect, XYPosition } from '@xyflow/react';
import { nodeTypes } from './nodos.tsx';
import type { CustomNode, Intencion } from './nodos.tsx';
import { LeftPanel } from './LeftPanel.tsx';
import { RightPanelNode } from './RightPanelNode.tsx';
import { RightPanelBot } from './RightPanelBot.tsx';
import { configInicial } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import '@xyflow/react/dist/style.css';
import './App.css';

// Prompt por defecto de los intent_node
const PROMPT_INTENT_POR_DEFECTO = 'Eres el encargado de identificar la intención del usuario.\nClasifica ÚNICAMENTE el último mensaje del usuario en una de las categorías disponibles.';

// Cuerpo por defecto de la función de los action_node
const ACCION_POR_DEFECTO = 'return ""';

// ------------------------------------------------------
// Contenido inicial del lienzo
// ------------------------------------------------------

// Intenciones del nodo de intención inicial
const intencionesIniciales: Intencion[] = [
  { name: 'QA_general', target: 'chatbot_QandA', sticky: false },
  { name: 'reserva_sala_estudio', target: 'reserva_sala_estudio', sticky: true },
];

// Nodos con los que arranca el lienzo
const nodosIniciales: CustomNode[] = [
  { id: 'intent_node', type: 'intent', position: { x: 250, y: 0 }, data: { name: 'intent_node', prompt: PROMPT_INTENT_POR_DEFECTO, intents: intencionesIniciales, default: 'chatbot_default' } },
  { id: 'chatbot_QandA', type: 'chatbot', position: { x: 0, y: 150 }, data: { name: 'chatbot_QandA', prompt: '', requiredFields: [], sets: [], clearIntent: [] } },
  { id: 'reserva_sala_estudio', type: 'bot', position: { x: 250, y: 150 }, data: { name: 'reserva_sala_estudio' } },
  { id: 'chatbot_default', type: 'chatbot', position: { x: 500, y: 150 }, data: { name: 'chatbot_default', prompt: '', requiredFields: [], sets: [], clearIntent: [] } },
  { id: 'hacer_reserva', type: 'action', position: { x: 250, y: 300 }, data: { name: 'hacer_reserva', action: ACCION_POR_DEFECTO, resets: [], clearIntent: [] } },
];

// Aristas con las que arranca el lienzo (source y target son los id de los nodos que unen)
const aristasIniciales: Edge[] = [];

// ------------------------------------------------------
// Opciones del lienzo
// ------------------------------------------------------

// Están fuera de los componentes para que no se cree un objeto nuevo cada vez que se redibuja la pantalla

// Todas las aristas terminan en flecha para que se vea el sentido del flujo de ejecución
const defaultEdgeOptions: DefaultEdgeOptions = {
  markerEnd: { type: MarkerType.ArrowClosed, width: 20, height: 20 },
};

// La posición de un nodo es la de su centro
const origenNodos: NodeOrigin = [0.5, 0.5];

// Estilo de las aristas que salen de los nodos de intención
const estiloAristaIntencion = { strokeDasharray: '6 4' };

// ------------------------------------------------------
// Creación de nodos nuevos
// ------------------------------------------------------

/**
 * Genera un id que no tenga ningún otro nodo, con el formato tipo_número (chatbot_1, chatbot_2...).
 *
 * Args:
 *     tipo: tipo del nodo nuevo.
 *     nodos: nodos que hay en el lienzo.
 *
 * Returns:
 *     string: primer id libre.
 */
function idGenerator(tipo: string, nodos: CustomNode[]): string {
  let numero = 1;
  let id = `${tipo}_${numero}`;

  // Mientras algún nodo ya tenga ese id, se prueba con el siguiente número
  while (nodos.some((nodo) => nodo.id === id)) {
    numero++;
    id = `${tipo}_${numero}`;
  }

  return id;
}

/**
 * Crea un nodo nuevo con los datos iniciales de su tipo.
 *
 * Args:
 *     tipo: tipo del nodo.
 *     id: id del nodo (también se usa como nombre inicial).
 *     posicion: posición del nodo en el lienzo.
 *
 * Returns:
 *     CustomNode: nodo listo para añadirlo al lienzo.
 *
 * Raises:
 *     Error: si el tipo no es uno de los soportados.
 */
function crearNodo(tipo: string, id: string, posicion: XYPosition): CustomNode {
  if (tipo === 'chatbot') {
    return { id: id, type: 'chatbot', position: posicion, data: { name: id, prompt: '', requiredFields: [], sets: [], clearIntent: [] } };
  }
  if (tipo === 'intent') {
    return { id: id, type: 'intent', position: posicion, data: { name: id, prompt: PROMPT_INTENT_POR_DEFECTO, intents: [], default: '' } };
  }
  if (tipo === 'action') {
    return { id: id, type: 'action', position: posicion, data: { name: id, action: ACCION_POR_DEFECTO, resets: [], clearIntent: [] } };
  }
  if (tipo === 'bot') {
    return { id: id, type: 'bot', position: posicion, data: { name: id } };
  }

  // Se lanza una excepción si el tipo no es uno de los soportados
  throw new Error(`Tipo de nodo desconocido: ${tipo}`);
}

// ------------------------------------------------------
// Aristas de los nodos de intención
// ------------------------------------------------------

/**
 * Crea las aristas que salen de los nodos de intención.
 *
 * Args:
 *     nodos: nodos del lienzo.
 *
 * Returns:
 *     Edge[]: aristas que salen de los nodos de intención.
 */
function creaAristasIntenciones(nodos: CustomNode[]): Edge[] {
  const aristas: Edge[] = [];

  for (const nodo of nodos) {
    if (nodo.type !== 'intent') {
      continue;
    }

    for (const [posicion, intencion] of nodo.data.intents.entries()) {
      if (!intencion.target) { // Si no se ha elegido el nodo destino
        continue;
      }
      aristas.push({
        id: `${nodo.id}__intencion_${posicion}`,
        source: nodo.id,
        target: intencion.target,
        label: intencion.name,
        style: estiloAristaIntencion,
        selectable: false,
        deletable: false,
      });
    }

    // Una arista del nodo por defecto
    if (nodo.data.default) {
      aristas.push({
        id: `${nodo.id}__default`,
        source: nodo.id,
        target: nodo.data.default,
        label: 'default',
        style: estiloAristaIntencion,
        selectable: false,
        deletable: false,
      });
    }
  }

  return aristas;
}

/**
 * Quita de un nodo las referencias a nodos borrados.
 *
 * Args:
 *     nodo: nodo del lienzo.
 *     idsBorrados: id de los nodos borrados.
 *
 * Returns:
 *     CustomNode: el mismo nodo si no guarda referencias a otros nodos, o una copia sin referencias a los nodos borrados.
 */
function quitarReferencias(nodo: CustomNode, idsBorrados: string[]): CustomNode {
  // Si es un nodo chatbot, se quitan de clear_intent
  if (nodo.type === 'chatbot') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));   // Lista nueva sin los id borrados
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  // Si es un nodo de acción, se quitan de clear_intent
  if (nodo.type === 'action') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));   // Lista nueva sin los id borrados
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  // Si no es de intención ni de acción, se devuelve el mismo nodo
  if (nodo.type !== 'intent') {
    return nodo;
  }

  // Quita toda referencia a nodos borrados
  const intenciones: Intencion[] = [];
  for (const intencion of nodo.data.intents) {
    if (idsBorrados.includes(intencion.target)) {
      intenciones.push({ ...intencion, target: '' });
    } else {
      intenciones.push(intencion);
    }
  }

  // Borra el nodo por defecto si era un nodo borrado
  let idDefault = nodo.data.default;
  if (idsBorrados.includes(idDefault)) {
    idDefault = '';
  }

  return { ...nodo, data: { ...nodo.data, intents: intenciones, default: idDefault } };
}

// ------------------------------------------------------
// Componente del editor
// ------------------------------------------------------

/**
 * Editor completo: barra lateral, lienzo y panel de la derecha.
 */
function Editor() {
  // Estado del editor (React vuelve a dibujar la pantalla cada vez que cambia)
  const [nodes, setNodes] = useState<CustomNode[]>(nodosIniciales);    // Nodos del lienzo
  const [edges, setEdges] = useState<Edge[]>(aristasIniciales);         // Aristas del lienzo
  const [config, setConfig] = useState<BotConfig>(configInicial);       // Configuración general del bot

  // Función de React Flow que convierte una posición de la pantalla en una posición del lienzo (para ajustar desplazamientos y zoom)
  const reactflow = useReactFlow();
  const screenToFlowPosition = reactflow.screenToFlowPosition;

  // ------------------------------------------------------
  // Funciones a las que llama React Flow
  // ------------------------------------------------------

  // Cada vez que el usuario hace algún cambio, React Flow avisa de los cmabios.
  // setNodes y setEdges reciben una función que devuelve la nueva lista a partir de la actual.
  // useCallback hace que se use siempre la misma función en lugar de crear una nueva cada vez que se redibuja la pantalla.

  // El usuario ha cambiado algo de los nodos
  const onNodesChange: OnNodesChange<CustomNode> = useCallback((cambios) => {
    setNodes((nodosActuales) => applyNodeChanges(cambios, nodosActuales));
  }, []);

  // El usuario ha borrado nodos
  const onNodesDelete: OnNodesDelete<CustomNode> = useCallback((nodosBorrados) => {
    // Quita de los nodos de intención las referencias a los nodos borrados
    const idsBorrados = nodosBorrados.map((nodo) => nodo.id);
    setNodes((nodosActuales) => nodosActuales.map((nodo) => quitarReferencias(nodo, idsBorrados)));

    setConfig((configActual) => {
      const entradaBorrada = nodosBorrados.some((nodo) => nodo.id === configActual.entryNode);
      if (!entradaBorrada) {
        return configActual;
      }
      return { ...configActual, entryNode: '' };  // Si el nodo borrado es el de entrada, entryNode pasa a ser el primer nodo añadido
    });
  }, []);

  // El usuario ha seleccionado o borrado aristas
  const onEdgesChange: OnEdgesChange = useCallback((cambios) => {
    setEdges((aristasActuales) => applyEdgeChanges(cambios, aristasActuales));
  }, []);

  // El usuario ha unido dos nodos con una arista
  // TODO impedir que un nodo se conecte consigo mismo y que tenga más de una arista de salida
  const onConnect: OnConnect = useCallback((conexion) => {
    setEdges((aristasActuales) => addEdge(conexion, aristasActuales));
  }, []);

  // ------------------------------------------------------
  // Funciones para soltar bloques de la barra lateral en el lienzo
  // ------------------------------------------------------

  // Mientras se arrastra un bloque por encima del lienzo, se indica que ahí se puede soltar (por defecto el navegador no deja soltar en ningún sitio)
  const onDragOver = useCallback((evento: DragEvent) => {
    evento.preventDefault();
    evento.dataTransfer.dropEffect = 'move';
  }, []);

  // Al soltar un bloque sobre el lienzo, se crea un nodo nuevo de su tipo en la posición del ratón
  const onDrop = useCallback((evento: DragEvent) => {
    evento.preventDefault();

    // Tipo de nodo que guardó la barra lateral al empezar a arrastrar el bloque
    const tipo = evento.dataTransfer.getData('application/reactflow');
    if (!tipo) {
      return;
    }

    const posicion = screenToFlowPosition({ x: evento.clientX, y: evento.clientY });

    setNodes((nodosActuales) => {
      const id = idGenerator(tipo, nodosActuales);
      const nodoNuevo = crearNodo(tipo, id, posicion);
      return [...nodosActuales, nodoNuevo];   // Lista nueva con los nodos actuales y el nuevo nodo
    });
  }, [screenToFlowPosition]);   // La función depende de la función externa screenToFlowPosition

  // ------------------------------------------------------
  // Panel de la derecha
  // ------------------------------------------------------

  // Nodo que está seleccionado (undefined si no hay ninguno)
  const nodoSeleccionado = nodes.find((nodo) => nodo.selected);

  // Si hay un nodo seleccionado se muestran sus propiedades, y si no, la configuración del bot
  let panelDerecho: ReactElement;
  if (nodoSeleccionado) {
    panelDerecho = <RightPanelNode nodo={nodoSeleccionado} nodos={nodes} camposEstado={config.stateFields} />;
  } else {
    panelDerecho = <RightPanelBot config={config} setConfig={setConfig} nodos={nodes} />;
  }

  // Aristas del lienzo
  const aristasIntenciones = creaAristasIntenciones(nodes);
  const todasLasAristas = [...edges, ...aristasIntenciones];

  return (
    <div className="editor">
      <LeftPanel />

      <div className="editor-lienzo">
        <ReactFlow
          nodes={nodes}                             // Nodos que se dibujan en el lienzo
          edges={todasLasAristas}                   // Aristas que se dibujan en el lienzo
          nodeTypes={nodeTypes}                     // Define el componente que dibuja cada tipo de nodo
          defaultEdgeOptions={defaultEdgeOptions}   // Define las opciones que se aplican a todas las aristas
          nodeOrigin={origenNodos}                  // Define el punto del nodo desde el que se mide su position
          onNodesChange={onNodesChange}             // Función que se llama cuando el usuario selecciona, mueve, borra o edita un nodo
          onNodesDelete={onNodesDelete}             // Función que se llama cuando el usuario borra nodos
          onEdgesChange={onEdgesChange}             // Función que se llama cuando el usuario selecciona o borra una arista
          onConnect={onConnect}                     // Función que se llama cuando el usuario une dos nodos con una arista
          onDragOver={onDragOver}                   // Función que se llama mientras el usuario arrastra un bloque por encima del lienzo
          onDrop={onDrop}                           // Función que se llama cuando el usuario suelta un bloque sobre el lienzo
          fitView={true}                            // Ajusta el zoom al arrancar para que se vean todos los nodos
        >
          <Controls />
        </ReactFlow>
      </div>

      {panelDerecho}
    </div>
  );
}

// ------------------------------------------------------
// Componente principal
// ------------------------------------------------------

/**
 * Componente principal de la web (lo dibuja main.tsx).
 * Envuelve el editor con ReactFlowProvider porque useReactFlow sólo funciona dentro de él.
 */
export function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}
