/**
 * En este archivo se define el componente principal del editor, divide la pantalla en tres partes:
 * - Barra lateral (izquierda): bloques que se arrastran al lienzo para crear nodos, lista de herramientas y lista de bases de conocimiento (LeftPanel.tsx).
 * - Lienzo (centro): nodos y aristas del bot, dibujados con React Flow.
 * - Panel (derecha): configuración del bot (RightPanelBot.tsx) o propiedades del nodo (RightPanelNode.tsx), herramienta (RightPanelTool.tsx) o base de conocimiento seleccionada (RightPanelKnowledge.tsx).
 *
 * Aquí se guarda todo el estado del editor (nodos, aristas, configuración del bot, herramientas y bases de conocimiento).
 */

// TODO lógica de generación de código
// TODO pensar manera de hablar con el chatbot en la web
import { useState, useCallback } from 'react';
import type { DragEvent, ReactElement } from 'react';
import { ReactFlow, ReactFlowProvider, Controls, Panel, MarkerType, applyNodeChanges, applyEdgeChanges, addEdge, useReactFlow } from '@xyflow/react';
import type { Edge, DefaultEdgeOptions, NodeOrigin, OnNodesChange, OnNodesDelete, OnEdgesChange, OnConnect, XYPosition } from '@xyflow/react';
import { nodeTypes } from './Nodes.tsx';
import type { CustomNode, Intent } from './Nodes.tsx';
import { LeftPanel } from './LeftPanel.tsx';
import { RightPanelNode } from './RightPanelNode.tsx';
import { RightPanelBot } from './RightPanelBot.tsx';
import { RightPanelTool } from './RightPanelTool.tsx';
import { RightPanelKnowledge } from './RightPanelKnowledge.tsx';
import { configInicial, nodoDeEntrada } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import { crearHerramienta } from './Tools.ts';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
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
const intencionesIniciales: Intent[] = [
  { name: 'QA_general', target: 'chatbot_QandA', sticky: false },
  { name: 'reserva_sala_estudio', target: 'reserva_sala_estudio', sticky: true },
];

// Nodos con los que arranca el lienzo
const nodosIniciales: CustomNode[] = [
  { id: 'intent_node', type: 'intent', position: { x: 250, y: 0 }, data: { name: 'intent_node', prompt: PROMPT_INTENT_POR_DEFECTO, intents: intencionesIniciales, default: 'chatbot_default' } },
  { id: 'chatbot_QandA', type: 'chatbot', position: { x: 0, y: 150 }, data: { name: 'chatbot_QandA', prompt: '', tools: [], parallelToolCalls: true, requiredFields: [], sets: [], knowledge: '', knowledgeTopK: 3, clearIntent: [] } },
  { id: 'reserva_sala_estudio', type: 'bot', position: { x: 250, y: 150 }, data: { name: 'reserva_sala_estudio', bot: '', clearIntent: [] } },
  { id: 'chatbot_default', type: 'chatbot', position: { x: 500, y: 150 }, data: { name: 'chatbot_default', prompt: '', tools: [], parallelToolCalls: true, requiredFields: [], sets: [], knowledge: '', knowledgeTopK: 3, clearIntent: [] } },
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

  // Mientras algún elemento ya tenga ese id, se prueba con el siguiente número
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

    const salidas: { destino: string; etiqueta: string }[] = [];
    for (const intencion of nodo.data.intents) {
      if (intencion.target) { // Si se ha elegido el nodo destino
        salidas.push({ destino: intencion.target, etiqueta: intencion.name });
      }
    }
    if (nodo.data.default) {
      salidas.push({ destino: nodo.data.default, etiqueta: 'default' });
    }

    // Se agrupan las etiquetas por nodo destino
    const etiquetas: Record<string, string[]> = {};
    for (const salida of salidas) {
      if (!(salida.destino in etiquetas)) {
        etiquetas[salida.destino] = [];
      }
      if (salida.etiqueta) {
        etiquetas[salida.destino].push(salida.etiqueta);
      }
    }

    // Una arista por nodo destino
    for (const destino in etiquetas) {
      aristas.push({
        id: `${nodo.id}__${destino}`,
        source: nodo.id,
        target: destino,
        label: etiquetas[destino].join(', '),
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

  // Si es un nodo subchatbot, se quitan de clear_intent
  if (nodo.type === 'bot') {
    const clearIntent = nodo.data.clearIntent.filter((id) => !idsBorrados.includes(id));   // Lista nueva sin los id borrados
    return { ...nodo, data: { ...nodo.data, clearIntent: clearIntent } };
  }

  // Si es un nodo de intención, se quita toda referencia a nodos borrados
  const intenciones: Intent[] = [];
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
  const [nodes, setNodes] = useState<CustomNode[]>(nodosIniciales);                 // Nodos del lienzo
  const [edges, setEdges] = useState<Edge[]>(aristasIniciales);                     // Aristas del lienzo
  const [config, setConfig] = useState<BotConfig>(configInicial);                   // Configuración general del bot
  const [herramientas, setHerramientas] = useState<Tool[]>([]);                     // Herramientas creadas
  const [idHerramientaSeleccionada, setIdHerramientaSeleccionada] = useState('');   // id de la herramienta seleccionada
  const [bases, setBases] = useState<KnowledgeBase[]>([]);                          // Bases de conocimiento creadas
  const [idBaseSeleccionada, setIdBaseSeleccionada] = useState('');                 // id de la base seleccionada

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
  const onConnect: OnConnect = useCallback((conexion) => {
    // Un nodo no se puede conectar consigo mismo
    if (conexion.source === conexion.target) {
      return;
    }

    setEdges((aristasActuales) => {
      // Se borra la arista que ya estaba conectada al nodo
      const aristasNuevas = aristasActuales.filter((arista) => arista.source !== conexion.source);
      return addEdge(conexion, aristasNuevas);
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
      const nodoNuevo = crearNodo(tipo, id, posicion);
      return [...nodosActuales, nodoNuevo];   // Lista nueva con los nodos actuales y el nuevo nodo
    });
  }, [screenToFlowPosition]);   // La función depende de la función externa screenToFlowPosition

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
    setIdHerramientaSeleccionada(id);
    setIdBaseSeleccionada('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));   // Copia de cada nodo sin seleccionar
  }

  /**
   * Crea una herramienta nueva y la selecciona.
   *
   * Args:
   *     tipo: tipo de la herramienta (save, set, sql, search o custom).
   */
  function nuevaHerramienta(tipo: string) {
    const id = idGenerator(tipo, herramientas);
    setHerramientas([...herramientas, crearHerramienta(tipo, id)]);   // Lista nueva con las herramientas actuales y la nueva
    seleccionarHerramienta(id);
  }

  /**
   * Guarda los cambios hechos a una herramienta.
   *
   * Args:
   *     herramientaModificada: herramienta con los cambios guardados.
   */
  function guardarHerramienta(herramientaModificada: Tool) {
    const herramientasNuevas: Tool[] = [];
    for (const herramienta of herramientas) {
      if (herramienta.id === herramientaModificada.id) {
        herramientasNuevas.push(herramientaModificada);
      } else {
        herramientasNuevas.push(herramienta);
      }
    }
    setHerramientas(herramientasNuevas);
  }

  /**
   * Borra una herramienta.
   *
   * Args:
   *     id: id de la herramienta.
   */
  function borrarHerramienta(id: string) {
    setHerramientas(herramientas.filter((herramienta) => herramienta.id !== id));   // Lista nueva sin esa herramienta
    setIdHerramientaSeleccionada('');

    // Se quita la herramienta de los nodos chatbot que la usen
    setNodes((nodosActuales) => nodosActuales.map((nodo) => {
      if (nodo.type !== 'chatbot') {
        return nodo;
      }
      const tools = nodo.data.tools.filter((idHerramienta) => idHerramienta !== id);   // Lista nueva sin esa herramienta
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
    setIdBaseSeleccionada(id);
    setIdHerramientaSeleccionada('');
    setNodes((nodosActuales) => nodosActuales.map((nodo) => ({ ...nodo, selected: false })));   // Copia de cada nodo sin seleccionar
  }

  /**
   * Crea una base de conocimiento nueva y la selecciona.
   */
  function nuevaBase() {
    const id = idGenerator('knowledge', bases);
    const baseNueva: KnowledgeBase = { id: id, name: id, source: 'path', path: '', documents: '', provider: 'openai', model: '' };
    setBases([...bases, baseNueva]);   // Lista nueva con las bases de conocimiento actuales y la nueva
    seleccionarBase(id);
  }

  /**
   * Guarda los cambios hechos a una base de conocimiento.
   *
   * Args:
   *     baseModificada: base de conocimiento con los cambios guardados.
   */
  function guardarBase(baseModificada: KnowledgeBase) {
    const basesNuevas: KnowledgeBase[] = [];
    for (const base of bases) {
      if (base.id === baseModificada.id) {
        basesNuevas.push(baseModificada);
      } else {
        basesNuevas.push(base);
      }
    }
    setBases(basesNuevas);
  }

  /**
   * Borra una base de conocimiento.
   *
   * Args:
   *     id: id de la base de conocimiento.
   */
  function borrarBase(id: string) {
    setBases(bases.filter((base) => base.id !== id));   // Lista nueva sin esa base de conocimiento
    setIdBaseSeleccionada('');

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
    const archivo = new Blob([JSON.stringify(proyecto, null, 2)], { type: 'application/json' });   // Archivo en memoria con el proyecto

    // Se crea un enlace de descarga y se pulsa
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = `${config.name || 'proyecto'}.json`;  // Se guarda con el nombre del bot (o "proyecto" si no tiene)
    enlace.click();
  }

  /**
   * Abre un proyecto guardado en un .json.
   */
  function abrirProyecto() {
    // Selector de archivos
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
        setIdHerramientaSeleccionada('');
        setIdBaseSeleccionada('');
      } catch {
        alert('El archivo no es un proyecto válido.');
      }
    };
    selector.click();
  }

  // ------------------------------------------------------
  // Panel de la derecha
  // ------------------------------------------------------

  // Nodo que está seleccionado (undefined si no hay ninguno)
  const nodoSeleccionado = nodes.find((nodo) => nodo.selected);

  // Herramienta seleccionada
  const herramientaSeleccionada = herramientas.find((herramienta) => herramienta.id === idHerramientaSeleccionada);

  // Base de conocimiento seleccionada
  const baseSeleccionada = bases.find((base) => base.id === idBaseSeleccionada);

  // Se muestran las propiedades del nodo, herramienta o base de conocimiento seleccionada, y si no, la configuración del bot
  let panelDerecho: ReactElement;
  if (nodoSeleccionado) {
    panelDerecho = (
      <RightPanelNode
        nodo={nodoSeleccionado}
        nodos={nodes}
        camposEstado={config.stateFields}
        herramientas={herramientas}
        bases={bases}
      />
    );
  } else if (herramientaSeleccionada) {
    panelDerecho = (
      <RightPanelTool
        herramienta={herramientaSeleccionada}
        camposEstado={config.stateFields}
        guardar={guardarHerramienta}
        borrar={() => borrarHerramienta(herramientaSeleccionada.id)}
      />
    );
  } else if (baseSeleccionada) {
    panelDerecho = (
      <RightPanelKnowledge
        base={baseSeleccionada}
        guardar={guardarBase}
        borrar={() => borrarBase(baseSeleccionada.id)}
      />
    );
  } else {
    panelDerecho = <RightPanelBot config={config} setConfig={setConfig} nodos={nodes} />;
  }

  // Al nodo de entrada se le añade la clase "nodo-entrada"
  const idEntrada = nodoDeEntrada(config, nodes);
  const nodosLienzo: CustomNode[] = [];
  for (const nodo of nodes) {
    let clase = '';
    if (nodo.id === idEntrada) {
      clase = 'nodo-entrada';
    }
    nodosLienzo.push({ ...nodo, className: clase });
  }

  // Aristas del lienzo
  const aristasIntenciones = creaAristasIntenciones(nodes);
  const todasLasAristas = [...edges, ...aristasIntenciones];

  return (
    <div className="editor">
      <LeftPanel
        herramientas={herramientas}
        idHerramientaSeleccionada={idHerramientaSeleccionada}
        seleccionarHerramienta={seleccionarHerramienta}
        nuevaHerramienta={nuevaHerramienta}
        bases={bases}
        idBaseSeleccionada={idBaseSeleccionada}
        seleccionarBase={seleccionarBase}
        nuevaBase={nuevaBase}
      />

      <div className="editor-lienzo">
        <ReactFlow
          nodes={nodosLienzo}                                         // Nodos que se dibujan en el lienzo
          edges={todasLasAristas}                                     // Aristas que se dibujan en el lienzo
          nodeTypes={nodeTypes}                                       // Define el componente que dibuja cada tipo de nodo
          defaultEdgeOptions={defaultEdgeOptions}                     // Define las opciones que se aplican a todas las aristas
          nodeOrigin={origenNodos}                                    // Define el punto del nodo desde el que se mide su position
          onNodesChange={onNodesChange}                               // Función que se llama cuando el usuario selecciona, mueve, borra o edita un nodo
          onNodesDelete={onNodesDelete}                               // Función que se llama cuando el usuario borra nodos
          onEdgesChange={onEdgesChange}                               // Función que se llama cuando el usuario selecciona o borra una arista
          onConnect={onConnect}                                       // Función que se llama cuando el usuario une dos nodos con una arista
          onDragOver={onDragOver}                                     // Función que se llama mientras el usuario arrastra un bloque por encima del lienzo
          onDrop={onDrop}                                             // Función que se llama cuando el usuario suelta un bloque sobre el lienzo
          onNodeClick={() => { setIdHerramientaSeleccionada(''); setIdBaseSeleccionada(''); }}      // Al hacer click en un nodo deja de haber una herramienta o base seleccionada
          onNodeDragStart={() => { setIdHerramientaSeleccionada(''); setIdBaseSeleccionada(''); }}  // Al arrastrar un nodo deja de haber una herramienta o base seleccionada
          onPaneClick={() => { setIdHerramientaSeleccionada(''); setIdBaseSeleccionada(''); }}      // Al hacer click en el lienzo deja de haber una herramienta o base seleccionada
          fitView={true}                                              // Ajusta el zoom al arrancar para que se vean todos los nodos
        >
          <Controls />

          {/* Botones para guardar y abrir el proyecto */}
          <Panel position="top-right">
            <button onClick={guardarProyecto}>Guardar proyecto</button>
            <button onClick={abrirProyecto}>Abrir proyecto</button>
          </Panel>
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
