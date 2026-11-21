/*
 * Editor: barra lateral (LeftPanel), lienzo de React Flow y panel derecho (RightPanel*).
 * Todo el estado del proyecto se guarda aquí para que no se pierda al cambiar de panel.
 */

import { useState, useCallback } from 'react';
import type { DragEvent, ReactElement } from 'react';
import { ReactFlow, ReactFlowProvider, Controls, Background, Panel, MarkerType, applyNodeChanges, applyEdgeChanges, addEdge, useReactFlow } from '@xyflow/react';
import type { Edge, DefaultEdgeOptions, NodeOrigin, OnNodesChange, OnNodesDelete, OnEdgesChange, OnConnect, XYPosition } from '@xyflow/react';
import { nodeTypes } from './Nodes.tsx';
import type { CustomNode, Intent } from './Nodes.tsx';
import { LeftPanel } from './LeftPanel.tsx';
import { RightPanelNode } from './RightPanelNode.tsx';
import { RightPanelBot } from './RightPanelBot.tsx';
import { RightPanelTool } from './RightPanelTool.tsx';
import { RightPanelKnowledge } from './RightPanelKnowledge.tsx';
import { configInic, entryNode } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import { crearHerramienta } from './Tools.ts';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import { generarCodigo, validarBot } from './CodeGenerator.ts';
import { ChatPanel, URL_SERVER } from './ChatPanel.tsx';
import '@xyflow/react/dist/style.css';
import './App.css';

const PROMPT_INTENT_POR_DEFECTO = 'Eres el encargado de identificar la intención del usuario.\nClasifica ÚNICAMENTE el último mensaje del usuario en una de las categorías disponibles.';
const ACCION_POR_DEFECTO = 'return ""';

// Esado incial del lienzo
const intentInic: Intent[] = [
  { name: 'QA_general', target: 'chatbot_QandA', sticky: false },
  { name: 'reserva_sala_estudio', target: 'reserva_sala_estudio', sticky: true },
];

const nodosInic: CustomNode[] = [
  { id: 'intent_node', type: 'intent', position: { x: 250, y: 0 }, data: { name: 'intent_node', prompt: PROMPT_INTENT_POR_DEFECTO, intents: intentInic, default: 'chatbot_default' } },
  { id: 'chatbot_QandA', type: 'chatbot', position: { x: 0, y: 150 }, data: { name: 'chatbot_QandA', prompt: '', tools: [], parallelToolCalls: true, requiredFields: [], sets: [], knowledge: '', knowledgeTopK: 3, clearIntent: [] } },
  { id: 'reserva_sala_estudio', type: 'bot', position: { x: 250, y: 150 }, data: { name: 'reserva_sala_estudio', bot: '', clearIntent: [] } },
  { id: 'chatbot_default', type: 'chatbot', position: { x: 500, y: 150 }, data: { name: 'chatbot_default', prompt: '', tools: [], parallelToolCalls: true, requiredFields: [], sets: [], knowledge: '', knowledgeTopK: 3, clearIntent: [] } },
  { id: 'hacer_reserva', type: 'action', position: { x: 250, y: 300 }, data: { name: 'hacer_reserva', action: ACCION_POR_DEFECTO, resets: [], clearIntent: [] } },
];

const aristasInic: Edge[] = [];

// Opciones del lienzo
const defaultEdgeOptions: DefaultEdgeOptions = {
  markerEnd: { type: MarkerType.ArrowClosed, width: 20, height: 20 },
};

// Con [0.5, 0.5] el nodo se suelta centrado en el ratón y no con la esquina
const origenNodos: NodeOrigin = [0.5, 0.5];

const estiloAristaIntent = { strokeDasharray: '6 4' };

type StateChat = {
  id: number;
  estado: 'loading' | 'listo' | 'error';
  error: string;
};

// Primer id libre con el formato tipo_número (chatbot_1, chatbot_2...). Sirve para nodos, tools y bases.
function idGenerator(tipo: string, elementos: { id: string }[]): string {
  let numero = 1;
  let id = `${tipo}_${numero}`;

  while (elementos.some((elemento) => elemento.id === id)) {
    numero++;
    id = `${tipo}_${numero}`;
  }

  return id;
}

/**
 * Crea un nodo con los valores por defecto de su tipo.
 * @throws {Error} si el tipo no es chatbot, intent, action o bot.
 */
function crearNodo(tipo: string, id: string, posicion: XYPosition): CustomNode {
  if (tipo === 'chatbot') {
    return { id: id, type: 'chatbot', position: posicion, data: { name: id, prompt: '', tools: [], parallelToolCalls: true, requiredFields: [], sets: [], knowledge: '', knowledgeTopK: 3, clearIntent: [] } };
  }
  if (tipo === 'intent') {
    return { id: id, type: 'intent', position: posicion, data: { name: id, prompt: PROMPT_INTENT_POR_DEFECTO, intents: [], default: '' } };
  }
  if (tipo === 'action') {
    return { id: id, type: 'action', position: posicion, data: { name: id, action: ACCION_POR_DEFECTO, resets: [], clearIntent: [] } };
  }
  if (tipo === 'bot') {
    return { id: id, type: 'bot', position: posicion, data: { name: id, bot: '', clearIntent: [] } };
  }

  throw new Error(`Tipo de nodo desconocido: ${tipo}`);
}

/**
 * Las aristas de los intent se calculan a partir de sus intenciones y del default.
 */
function creaAristasIntents(nodos: CustomNode[]): Edge[] {
  const aristas: Edge[] = [];

  for (const nodo of nodos) {
    if (nodo.type !== 'intent') {
      continue;
    }

    const nextNodes: { destino: string; tag: string }[] = [];
    for (const intent of nodo.data.intents) {
      if (intent.target) {
        nextNodes.push({ destino: intent.target, tag: intent.name });
      }
    }
    if (nodo.data.default) {
      nextNodes.push({ destino: nodo.data.default, tag: 'default' });
    }

    const etiquetas: Record<string, string[]> = {};
    for (const nextNode of nextNodes) {
      if (!(nextNode.destino in etiquetas)) {
        etiquetas[nextNode.destino] = [];
      }
      if (nextNode.tag) {
        etiquetas[nextNode.destino].push(nextNode.tag);
      }
    }

    for (const destino in etiquetas) {
      aristas.push({
        id: `${nodo.id}__${destino}`,
        source: nodo.id,
        target: destino,
        label: etiquetas[destino].join(', '),
        style: estiloAristaIntent,
        selectable: false,
        deletable: false,
      });
    }
  }

  return aristas;
}

// Al borrar nodos hay que quitarlos de los clearIntent y de los destinos de los intent nodes
function quitarRefs(nodo: CustomNode, idsBorrados: string[]): CustomNode {
  if (nodo.type === 'chatbot') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  if (nodo.type === 'action') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  if (nodo.type === 'bot') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  // La intención se deja con el destino vacío en vez de borrarla
  const intents: Intent[] = [];
  for (const intent of nodo.data.intents) {
    if (idsBorrados.includes(intent.target)) {
      intents.push({ ...intent, target: '' });
    } else {
      intents.push(intent);
    }
  }

  let idDefault = nodo.data.default;
  if (idsBorrados.includes(idDefault)) {
    idDefault = '';
  }

  return { ...nodo, data: { ...nodo.data, intents: intents, default: idDefault } };
}

// ------------------------------------------------------
// Editor
// ------------------------------------------------------

function Editor() {
  const [nodes, setNodes] = useState<CustomNode[]>(nodosInic);
  const [edges, setEdges] = useState<Edge[]>(aristasInic);
  const [config, setConfig] = useState<BotConfig>(configInic);
  const [herramientas, setHerramientas] = useState<Tool[]>([]);
  const [idHerramientaSelec, setIdHerramientaSelec] = useState('');
  const [bases, setBases] = useState<KnowledgeBase[]>([]);
  const [idBaseSelec, setIdBaseSelec] = useState('');
  const [chat, setChat] = useState<StateChat | null>(null);

  const reactflow = useReactFlow();
  const screenToFlowPosition = reactflow.screenToFlowPosition;

  // Callbacks de React Flow

  const onNodesChange: OnNodesChange<CustomNode> = useCallback((cambios) => {
    setNodes((nodosActuales) => applyNodeChanges(cambios, nodosActuales));
  }, []);

  const onNodesDelete: OnNodesDelete<CustomNode> = useCallback((nodosBorrados) => {
    const idsBorrados = nodosBorrados.map((nodo) => nodo.id);
    setNodes((nodosActuales) => nodosActuales.map((nodo) => quitarRefs(nodo, idsBorrados)));

    setConfig((configActual) => {
      const entradaBorrada = nodosBorrados.some((nodo) => nodo.id === configActual.entryNode);
      if (!entradaBorrada) {
        return configActual;
      }
      return { ...configActual, entryNode: '' };  // Si el nodo borrado es el de entrada, entryNode pasa a ser el primer nodo añadido
    });
  }, []);

  const onEdgesChange: OnEdgesChange = useCallback((cambios) => {
    setEdges((aristasActuales) => applyEdgeChanges(cambios, aristasActuales));
  }, []);

  const onConnect: OnConnect = useCallback((conexion) => {
    if (conexion.source === conexion.target) {
      return;
    }

    setEdges((aristasActuales) => {
      // Cada nodo tiene un único goto, así que la arista nueva sustituye a la vieja
      const aristasNew = aristasActuales.filter((arista) => arista.source !== conexion.source);
      return addEdge(conexion, aristasNew);
    });
  }, []);

  // Arrastrar bloques de la barra lateral al lienzo

  const onDragOver = useCallback((evento: DragEvent) => {
    evento.preventDefault();
    evento.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback((evento: DragEvent) => {
    evento.preventDefault();

    // Lo guarda LeftPanel en onDragStart
    const tipo = evento.dataTransfer.getData('application/tipoNodo');
    if (!tipo) {
      return;
    }

    const posicion = screenToFlowPosition({ x: evento.clientX, y: evento.clientY });

    setNodes((nodosActuales) => {
      const id = idGenerator(tipo, nodosActuales);
      const nodoNew = crearNodo(tipo, id, posicion);
      return [...nodosActuales, nodoNew];
    });
  }, [screenToFlowPosition]);

  // ------------------------------------------------------
  // Herramientas y bases de conocimiento
  // ------------------------------------------------------

  // Se deseleccionan los nodos para que el panel derecho muestre la herramienta
  function seleccionarHerramienta(id: string) {
    setIdHerramientaSelec(id);
    setIdBaseSelec('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));
  }

  function newHerramienta(tipo: string) {
    const id = idGenerator(tipo, herramientas);
    setHerramientas([...herramientas, crearHerramienta(tipo, id)]);
    seleccionarHerramienta(id);
  }

  function guardarHerramienta(herramientaMod: Tool) {
    const herramientasNew: Tool[] = [];
    for (const herramienta of herramientas) {
      if (herramienta.id === herramientaMod.id) {
        herramientasNew.push(herramientaMod);
      } else {
        herramientasNew.push(herramienta);
      }
    }
    setHerramientas(herramientasNew);
  }

  // Se quita de los chatbots que la tenían
  function borrarHerramienta(id: string) {
    setHerramientas(herramientas.filter((herramienta) => herramienta.id !== id));
    setIdHerramientaSelec('');

    setNodes((nodosActuales) => nodosActuales.map((nodo) => {
      if (nodo.type !== 'chatbot') {
        return nodo;
      }
      const tools = nodo.data.tools.filter((idHerramienta) => idHerramienta !== id);
      return { ...nodo, data: { ...nodo.data, tools: tools } };
    }));
  }

  function seleccionarBase(id: string) {
    setIdBaseSelec(id);
    setIdHerramientaSelec('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));
  }

  function newBase() {
    const id = idGenerator('knowledge', bases);
    const baseNew: KnowledgeBase = { id: id, name: id, source: 'path', path: '', documents: '', provider: 'openai', model: '' };
    setBases([...bases, baseNew]);
    seleccionarBase(id);
  }

  function guardarBase(baseMod: KnowledgeBase) {
    const basesNew: KnowledgeBase[] = [];
    for (const base of bases) {
      if (base.id === baseMod.id) {
        basesNew.push(baseMod);
      } else {
        basesNew.push(base);
      }
    }
    setBases(basesNew);
  }

  function borrarBase(id: string) {
    setBases(bases.filter((base) => base.id !== id));
    setIdBaseSelec('');

    setNodes((nodosActuales) => nodosActuales.map((nodo) => {
      if (nodo.type !== 'chatbot' || nodo.data.knowledge !== id) {
        return nodo;
      }
      return { ...nodo, data: { ...nodo.data, knowledge: '' } };
    }));
  }

  // ------------------------------------------------------
  // Botones de la barra superior
  // ------------------------------------------------------

  function guardarProyecto() {
    const proyecto = { nodes: nodes, edges: edges, config: config, herramientas: herramientas, bases: bases };
    const archivo = new Blob([JSON.stringify(proyecto, null, 2)], { type: 'application/json' });

    // Se crea un enlace y se pulsa
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = `${config.name || 'proyecto'}.json`;
    enlace.click();
  }

  function abrirProyecto() {
    const selector = document.createElement('input');
    selector.type = 'file';
    selector.accept = '.json';

    selector.onchange = async () => {
      const archivo = selector.files?.[0];
      if (!archivo) {
        return;
      }

      try {
        const proyecto = JSON.parse(await archivo.text());
        setNodes(proyecto.nodes);
        setEdges(proyecto.edges);
        setConfig(proyecto.config);
        setHerramientas(proyecto.herramientas);
        setBases(proyecto.bases);
        setIdHerramientaSelec('');
        setIdBaseSelec('');
      } catch {
        alert('El archivo no es un proyecto válido.');
      }
    };
    selector.click();
  }

  function revisarBot() {
    try {
      validarBot(config, nodes, edges, herramientas, bases);
      alert('El bot es válido.');
    } catch (error) {
      alert((error as Error).message);
    }
  }

  function descargarCodigo() {
    let codigo: string;
    try {
      codigo = generarCodigo(config, nodes, edges, herramientas, bases);
    } catch (error) {
      alert((error as Error).message);
      return;
    }

    const archivo = new Blob([codigo], { type: 'text/x-python' });
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = `${config.name || 'chatbot'}.py`;
    enlace.click();
  }

  /**
   * Manda el código generado al servidor y abre el chat
   */
  async function probarBot() {
    let codigo: string;
    try {
      codigo = generarCodigo(config, nodes, edges, herramientas, bases);
    } catch (error) {
      alert((error as Error).message);
      return;
    }

    const id = Date.now();
    setChat({ id: id, estado: 'loading', error: '' });

    let chatNew: StateChat;
    try {
      const respuesta = await fetch(`${URL_SERVER}/new_bot`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: codigo }),
      });

      if (respuesta.ok) {
        chatNew = { id: id, estado: 'listo', error: '' };
      } else {
        const datos = await respuesta.json();
        chatNew = { id: id, estado: 'error', error: datos.detail };
      }
    } catch {
      chatNew = { id: id, estado: 'error', error: 'Servidor desconectado. Ejecuta "uvicorn server:app" desde la carpeta TaskGraph.' };
    }

    setChat((chatActual) => {
      if (chatActual && chatActual.id === id) {
        return chatNew;
      }
      return chatActual;
    });
  }

  // ------------------------------------------------------
  // Panel de la derecha
  // ------------------------------------------------------

  const nodoSelec = nodes.find((nodo) => nodo.selected);
  const herramientaSelec = herramientas.find((herramienta) => herramienta.id === idHerramientaSelec);
  const baseSelec = bases.find((base) => base.id === idBaseSelec);

  // Si no hay nada seleccionado se muestra la configuración del bot
  let panelDerecho: ReactElement;
  if (nodoSelec) {
    panelDerecho = (
      <RightPanelNode
        nodo={nodoSelec}
        nodos={nodes}
        camposEstado={config.stateFields}
        herramientas={herramientas}
        bases={bases}
      />
    );
  } else if (herramientaSelec) {
    panelDerecho = (
      <RightPanelTool
        herramienta={herramientaSelec}
        camposEstado={config.stateFields}
        guardar={guardarHerramienta}
        borrar={() => borrarHerramienta(herramientaSelec.id)}
      />
    );
  } else if (baseSelec) {
    panelDerecho = (
      <RightPanelKnowledge
        base={baseSelec}
        guardar={guardarBase}
        borrar={() => borrarBase(baseSelec.id)}
      />
    );
  } else {
    panelDerecho = <RightPanelBot config={config} setConfig={setConfig} nodos={nodes} herramientas={herramientas} setHerramientas={setHerramientas} />;
  }

  // El nodo de entrada se resalta con la clase nodo-entrada
  const idEntrada = entryNode(config, nodes);
  const nodosLienzo: CustomNode[] = [];
  for (const nodo of nodes) {
    let clase = '';
    if (nodo.id === idEntrada) {
      clase = 'nodo-entrada';
    }
    nodosLienzo.push({ ...nodo, className: clase });
  }

  const aristasIntents = creaAristasIntents(nodes);
  const allLasAristas = [...edges, ...aristasIntents];

  return (
    <div className="editor">
      <LeftPanel
        herramientas={herramientas}
        idHerramientaSelec={idHerramientaSelec}
        seleccionarHerramienta={seleccionarHerramienta}
        newHerramienta={newHerramienta}
        bases={bases}
        idBaseSelec={idBaseSelec}
        seleccionarBase={seleccionarBase}
        newBase={newBase}
      />

      <div className="lienzo">
        <ReactFlow
          nodes={nodosLienzo}
          edges={allLasAristas}
          nodeTypes={nodeTypes}
          defaultEdgeOptions={defaultEdgeOptions}
          nodeOrigin={origenNodos}
          onNodesChange={onNodesChange}
          onNodesDelete={onNodesDelete}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onDragOver={onDragOver}
          onDrop={onDrop}
          onNodeClick={() => { setIdHerramientaSelec(''); setIdBaseSelec(''); }}
          onNodeDragStart={() => { setIdHerramientaSelec(''); setIdBaseSelec(''); }}
          onPaneClick={() => { setIdHerramientaSelec(''); setIdBaseSelec(''); }}
          fitView={true}
        >
          <Controls />

          <Panel position="top-right" className="barra-botones">
            <button onClick={guardarProyecto}>Guardar proyecto</button>
            <button onClick={abrirProyecto}>Abrir proyecto</button>
            <button onClick={revisarBot}>Revisar bot</button>
            <button className="boton-generar-codigo" onClick={descargarCodigo}>Generar código</button>
            <button className="boton-generar-codigo" onClick={probarBot}>Probar chatbot</button>
          </Panel>

          {/* key={chat.id} para que cada prueba empiece con un chat vacío */}
          {chat && (
            <Panel position="bottom-right">
              <ChatPanel
                key={chat.id}
                estado={chat.estado}
                error={chat.error}
                msgInic={config.welcomeMessage}
                cerrar={() => setChat(null)}
              />
            </Panel>
          )}

          <Background gap={20} />
        </ReactFlow>
      </div>

      {panelDerecho}
    </div>
  );
}

// Editor sólo funciona dentro de ReactFlowProvider porque usa useReactFlow
export function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}
