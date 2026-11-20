/**
 * En este archivo se define el componente principal del editor, divide la pantalla en tres partes:
 * - Barra lateral (izquierda): bloques que se arrastran al lienzo para crear nodos, lista de herramientas y lista de bases de conocimiento (LeftPanel.tsx).
 * - Lienzo (centro): nodos y aristas del bot, dibujados con React Flow.
 * - Panel (derecha): configuración del bot (RightPanelBot.tsx) o propiedades del nodo (RightPanelNode.tsx), herramienta (RightPanelTool.tsx) o base de conocimiento seleccionada (RightPanelKnowledge.tsx).
 *
 * Aquí se guarda todo el estado del editor (nodos, aristas, configuración del bot, herramientas y bases de conocimiento).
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

// ------------------------------------------------------
// Contenido inicial del lienzo
// ------------------------------------------------------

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

const estiloAristaIntent = { strokeDasharray: '6 4' };

// Ventana de chat para probar el bot
type StateChat = {
  id: number;
  estado: 'loading' | 'listo' | 'error';
  error: string;
};

// ------------------------------------------------------
// Creación de nodos nuevos
// ------------------------------------------------------

/**
 * Genera un id que no tenga ningún otro elemento, con el formato tipo_número (chatbot_1, chatbot_2...).
 *
 * Args:
 *     tipo: prefijo del id.
 *     elementos: nodos que hay en el lienzo, herramientas creadas o bases de conocimiento creadas.
 *
 * Returns:
 *     string: primer id libre.
 */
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

    // Se agrupan las etiquetas por nodo destino
    const etiquetas: Record<string, string[]> = {};
    for (const nextNode of nextNodes) {
      if (!(nextNode.destino in etiquetas)) {
        etiquetas[nextNode.destino] = [];
      }
      if (nextNode.tag) {
        etiquetas[nextNode.destino].push(nextNode.tag);
      }
    }

    // Una arista por nodo destino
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

  // Si es un nodo de intención, se quita toda referencia a nodos borrados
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
// Componente del editor
// ------------------------------------------------------

/**
 * Editor completo: barra lateral, lienzo y panel de la derecha.
 */
function Editor() {
  // Estado del editor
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

  // ------------------------------------------------------
  // Funciones a las que llama React Flow
  // ------------------------------------------------------

  // El usuario ha cambiado algo de los nodos
  const onNodesChange: OnNodesChange<CustomNode> = useCallback((cambios) => {
    setNodes((nodosActuales) => applyNodeChanges(cambios, nodosActuales));
  }, []);

  // El usuario ha borrado nodos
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

  // El usuario ha seleccionado o borrado aristas
  const onEdgesChange: OnEdgesChange = useCallback((cambios) => {
    setEdges((aristasActuales) => applyEdgeChanges(cambios, aristasActuales));
  }, []);

  // El usuario ha unido dos nodos con una arista
  const onConnect: OnConnect = useCallback((conexion) => {
    if (conexion.source === conexion.target) {
      return;
    }

    setEdges((aristasActuales) => {
      // Se borra la arista que ya estaba conectada al nodo
      const aristasNew = aristasActuales.filter((arista) => arista.source !== conexion.source);
      return addEdge(conexion, aristasNew);
    });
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
  // Funciones para manejar las herramientas
  // ------------------------------------------------------

  /**
   * Selecciona una herramienta.
   *
   * Args:
   *     id: id de la herramienta.
   */
  function seleccionarHerramienta(id: string) {
    setIdHerramientaSelec(id);
    setIdBaseSelec('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));
  }

  /**
   * Crea una herramienta nueva y la selecciona.
   *
   * Args:
   *     tipo: tipo de la herramienta (save, set, sql, search o custom).
   */
  function newHerramienta(tipo: string) {
    const id = idGenerator(tipo, herramientas);
    setHerramientas([...herramientas, crearHerramienta(tipo, id)]);
    seleccionarHerramienta(id);
  }

  /**
   * Guarda los cambios hechos a una herramienta.
   *
   * Args:
   *     herramientaMod: herramienta con los cambios guardados.
   */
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

  /**
   * Borra una herramienta.
   *
   * Args:
   *     id: id de la herramienta.
   */
  function borrarHerramienta(id: string) {
    setHerramientas(herramientas.filter((herramienta) => herramienta.id !== id));
    setIdHerramientaSelec('');

    // Se quita la herramienta de los nodos chatbot que la usen
    setNodes((nodosActuales) => nodosActuales.map((nodo) => {
      if (nodo.type !== 'chatbot') {
        return nodo;
      }
      const tools = nodo.data.tools.filter((idHerramienta) => idHerramienta !== id);
      return { ...nodo, data: { ...nodo.data, tools: tools } };
    }));
  }

  // ------------------------------------------------------
  // Funciones para manejar las bases de conocimiento
  // ------------------------------------------------------

  /**
   * Selecciona una base de conocimiento.
   *
   * Args:
   *     id: id de la base de conocimiento.
   */
  function seleccionarBase(id: string) {
    setIdBaseSelec(id);
    setIdHerramientaSelec('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));
  }

  /**
   * Crea una base de conocimiento nueva y la selecciona.
   */
  function newBase() {
    const id = idGenerator('knowledge', bases);
    const baseNew: KnowledgeBase = { id: id, name: id, source: 'path', path: '', documents: '', provider: 'openai', model: '' };
    setBases([...bases, baseNew]);
    seleccionarBase(id);
  }

  /**
   * Guarda los cambios hechos a una base de conocimiento.
   *
   * Args:
   *     baseMod: base de conocimiento con los cambios guardados.
   */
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

  /**
   * Borra una base de conocimiento.
   *
   * Args:
   *     id: id de la base de conocimiento.
   */
  function borrarBase(id: string) {
    setBases(bases.filter((base) => base.id !== id));
    setIdBaseSelec('');

    // Se quita la base de conocimiento de los nodos chatbot que la usen
    setNodes((nodosActuales) => nodosActuales.map((nodo) => {
      if (nodo.type !== 'chatbot' || nodo.data.knowledge !== id) {
        return nodo;
      }
      return { ...nodo, data: { ...nodo.data, knowledge: '' } };
    }));
  }

  // ------------------------------------------------------
  // Funciones para guardar y abrir el proyecto
  // ------------------------------------------------------

  /**
   * Descarga el proyecto en un .json.
   */
  function guardarProyecto() {
    const proyecto = { nodes: nodes, edges: edges, config: config, herramientas: herramientas, bases: bases };
    const archivo = new Blob([JSON.stringify(proyecto, null, 2)], { type: 'application/json' });

    // Se crea un enlace de descarga y se pulsa
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = `${config.name || 'proyecto'}.json`;
    enlace.click();
  }

  /**
   * Abre un proyecto guardado en un .json.
   */
  function abrirProyecto() {
    const selector = document.createElement('input');
    selector.type = 'file';
    selector.accept = '.json';

    // Se abre el proyecto del archivo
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

  /**
   * Comprueba si el bot es válido y se lo dice al usuario
   */
  function revisarBot() {
    try {
      validarBot(config, nodes, edges, herramientas, bases);
      alert('El bot es válido.');
    } catch (error) {
      alert((error as Error).message);
    }
  }

  /**
   * Genera y descarga el código Python del bot (si el bot no es válido únicamente muestra el error)
   */
  function descargarCodigo() {
    let codigo: string;
    try {
      codigo = generarCodigo(config, nodes, edges, herramientas, bases);
    } catch (error) {
      alert((error as Error).message);
      return;
    }

    const archivo = new Blob([codigo], { type: 'text/x-python' });

    // Se crea un enlace de descarga y se pulsa
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = `${config.name || 'chatbot'}.py`;
    enlace.click();
  }

  /**
   * Manda el código del bot al servidor para construirlo y abre la ventana de chat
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

  // Se muestran las propiedades del nodo, herramienta o base de conocimiento seleccionada, y si no, la configuración del bot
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

  // Al nodo de entrada se le añade la clase "nodo-entrada"
  const idEntrada = entryNode(config, nodes);
  const nodosLienzo: CustomNode[] = [];
  for (const nodo of nodes) {
    let clase = '';
    if (nodo.id === idEntrada) {
      clase = 'nodo-entrada';
    }
    nodosLienzo.push({ ...nodo, className: clase });
  }

  // Aristas del lienzo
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

          {/* Botones para guardar, abrir el proyecto y para descargar el código */}
          <Panel position="top-right" className="barra-botones">
            <button onClick={guardarProyecto}>Guardar proyecto</button>
            <button onClick={abrirProyecto}>Abrir proyecto</button>
            <button onClick={revisarBot}>Revisar bot</button>
            <button className="boton-generar-codigo" onClick={descargarCodigo}>Generar código</button>
            <button className="boton-generar-codigo" onClick={probarBot}>Probar chatbot</button>
          </Panel>

          {/* Ventana de chat */}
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
