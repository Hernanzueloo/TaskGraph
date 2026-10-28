/**
 * En este archivo se define el panel de la derecha que permite editar los parámetros del nodo seleccionado.
 */

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import { camposElegibles } from './BotConfig.ts';
import type { ActionNode, ChatbotNode, CustomNode, FieldValue, Intent, IntentNode } from './Nodes.tsx';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './RightPanel.css';

// Properties que recibe el panel
type RightPanelNodeProps = {
  nodo: CustomNode;                     // Nodo seleccionado cuyos parámetros se editan
  nodos: CustomNode[];                  // Nodos del lienzo
  camposEstado: string[];               // Campos extra del estado
  herramientas: Tool[];                 // Herramientas creadas
  bases: KnowledgeBase[];               // Bases de conocimiento creadas
};

/**
 * Panel con los parámetros del nodo seleccionado.
 *
 * Args:
 *     nodo: nodo seleccionado.
 *     nodos: nodos del lienzo.
 *     camposEstado: campos extra del estado.
 *     herramientas: herramientas creadas.
 *     bases: bases de conocimiento creadas.
 */
export function RightPanelNode({ nodo, nodos, camposEstado, herramientas, bases }: RightPanelNodeProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Propiedades</div>

      {/* name (todos los nodos) */}
      <label className="right-panel-campo">
        Nombre
        <input
          value={nodo.data.name}
          onChange={(evento) => updateNodeData(nodo.id, { name: evento.target.value })}
        />
      </label>

      {/* prompt (sólo nodos chatbot y de intención) */}
      {(nodo.type === 'chatbot' || nodo.type === 'intent')
      && (<label className="right-panel-campo">
          Prompt
          <textarea
            value={nodo.data.prompt}
            onChange={(evento) => updateNodeData(nodo.id, { prompt: evento.target.value })}
          />
        </label>
      )}

      {/* Si es un nodo chatbot */}
      {nodo.type === 'chatbot' && (
        <SeccionChatbot
          nodo={nodo}
          nodos={nodos}
          camposEstado={camposEstado}
          herramientas={herramientas}
          bases={bases}
        />
      )}

      {/* Si es un nodo de intención */}
      {nodo.type === 'intent' && <SeccionIntenciones nodo={nodo} nodos={nodos} />}

      {/* Si es un nodo de acción */}
      {nodo.type === 'action' && <SeccionAccion nodo={nodo} nodos={nodos} camposEstado={camposEstado} />}

      {/* Si es un nodo subchatbot */}
      {nodo.type === 'bot' && (
        <>
          {/* bot */}
          <div className="right-panel-seccion">Subchatbot</div>
          <div className="right-panel-ayuda">
            El subchatbot se diseña y se guarda en su propio proyecto. Tiene su propio estado y, si guarda la memoria en SQLite, tiene que usar un archivo distinto al de este bot.
          </div>

          <label className="right-panel-campo">
            Nombre del proyecto del subchatbot
            <input
              value={nodo.data.bot}
              placeholder="reservas"
              onChange={(evento) => updateNodeData(nodo.id, { bot: evento.target.value })}
            />
          </label>

          {/* clear_intent */}
          <div className="right-panel-seccion">Borrar la sticky intention de</div>

          <CasillasClearIntent
            seleccionados={nodo.data.clearIntent}
            nodos={nodos}
            guardar={(clearIntent) => updateNodeData(nodo.id, { clearIntent: clearIntent })}
          />
        </>
      )}
    </div>
  );
}

// ------------------------------------------------------
// Nodos chatbot
// ------------------------------------------------------

// Properties que recibe la sección de los nodos chatbot
type SeccionChatbotProps = {
  nodo: ChatbotNode;                    // Nodo chatbot seleccionado
  nodos: CustomNode[];                  // Nodos del lienzo
  camposEstado: string[];               // Campos extra del estado
  herramientas: Tool[];                 // Herramientas creadas
  bases: KnowledgeBase[];               // Bases de conocimiento creadas
};

/**
 * Zona del panel para editar las props de un nodo chatbot.
 *
 * Args:
 *     nodo: nodo chatbot seleccionado.
 *     nodos: nodos del lienzo.
 *     camposEstado: campos extra del estado.
 *     herramientas: herramientas creadas.
 *     bases: bases de conocimiento creadas.
 */
function SeccionChatbot({ nodo, nodos, camposEstado, herramientas, bases }: SeccionChatbotProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;
  
  const casillasHerramientas: ReactElement[] = [];
  for (const herramienta of herramientas) {
    casillasHerramientas.push(
      <label key={herramienta.id} className="right-panel-check">
        <input
          type="checkbox"
          checked={nodo.data.tools.includes(herramienta.id)}
          onChange={(evento) => updateNodeData(nodo.id, { tools: cambiarSeleccion(nodo.data.tools, herramienta.id, evento.target.checked) })}
        />
        {herramienta.name}
      </label>
    );
  }

  // Se crea una opción por cada base de conocimiento
  const opcionesBases: ReactElement[] = [];
  for (const base of bases) {
    opcionesBases.push(
      <option key={base.id} value={base.id}>{base.name}</option>
    );
  }

  return (
    <>
      {/* tools */}
      <div className="right-panel-seccion">Herramientas</div>

      {casillasHerramientas}
      {herramientas.length === 0 && <div className="right-panel-vacio">No hay herramientas creadas</div>}

      {/* parallel_tool_calls */}
      {nodo.data.tools.length > 0 && (
        <label className="right-panel-check">
          <input
            type="checkbox"
            checked={nodo.data.parallelToolCalls}
            onChange={(evento) => updateNodeData(nodo.id, { parallelToolCalls: evento.target.checked })}
          />
          Permitir llamar a varias herramientas en un mismo mensaje
        </label>
      )}

      {/* required_fields */}
      <div className="right-panel-seccion">Campos necesarios para avanzar</div>

      <CasillasCamposEstado
        seleccionados={nodo.data.requiredFields}
        camposEstado={camposEstado}
        guardar={(requiredFields) => updateNodeData(nodo.id, { requiredFields: requiredFields })}
      />

      {/* sets */}
      <div className="right-panel-seccion">Campos que se modifican al pasar</div>

      <ListaCampoValor
        lista={nodo.data.sets}
        camposEstado={camposEstado}
        guardar={(sets) => updateNodeData(nodo.id, { sets: sets })}
      />

      {/* knowledge */}
      <div className="right-panel-seccion">Base de conocimiento (RAG)</div>

      {bases.length === 0 && <div className="right-panel-vacio">No hay bases de conocimiento creadas</div>}
      {bases.length > 0 && (
        <label className="right-panel-campo">
          Base de conocimiento en la que se buscan los documentos para responder
          <select
            value={nodo.data.knowledge}
            onChange={(evento) => updateNodeData(nodo.id, { knowledge: evento.target.value })}
          >
            <option value="">Ninguna</option>
            {opcionesBases}
          </select>
        </label>
      )}

      {/* knowledge_top_k (si el nodo tiene base de conocimiento) */}
      {nodo.data.knowledge && (
        <label className="right-panel-campo">
          Número de documentos que se recuperan
          <input
            type="number"
            min={1}
            value={nodo.data.knowledgeTopK}
            onChange={(evento) => updateNodeData(nodo.id, { knowledgeTopK: Number(evento.target.value) })}
          />
        </label>
      )}

      {/* clear_intent */}
      <div className="right-panel-seccion">Borrar la sticky intention de</div>

      <CasillasClearIntent
        seleccionados={nodo.data.clearIntent}
        nodos={nodos}
        guardar={(clearIntent) => updateNodeData(nodo.id, { clearIntent: clearIntent })}
      />
    </>
  );
}

// ------------------------------------------------------
// Nodos de intención
// ------------------------------------------------------

// Properties que recibe la sección de las intenciones
type SeccionIntencionesProps = {
  nodo: IntentNode;       // Nodo de intención seleccionado
  nodos: CustomNode[];    // Nodos del lienzo
};

/**
 * Zona del panel para editar las intenciones.
 *
 * Args:
 *     nodo: nodo de intención seleccionado.
 *     nodos: nodos del lienzo.
 */
function SeccionIntenciones({ nodo, nodos }: SeccionIntencionesProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Cambia los campos de una intención.
   *
   * Args:
   *     posicion: posición de la intención en la lista.
   *     cambios: campos que cambian y su nuevo valor.
   */
  function cambiarIntencion(posicion: number, cambios: Partial<Intent>) {
    const intenciones = [...nodo.data.intents];
    intenciones[posicion] = { ...intenciones[posicion], ...cambios };   // Copia de la intención con los campos de cambios sobrescritos
    updateNodeData(nodo.id, { intents: intenciones });
  }

  /**
   * Borra una intención.
   *
   * Args:
   *     posicion: posición de la intención en la lista.
   */
  function borrarIntencion(posicion: number) {
    const intenciones = [...nodo.data.intents];
    intenciones.splice(posicion, 1);   // Se borra 1 elemento a partir de posicion
    updateNodeData(nodo.id, { intents: intenciones });
  }

  /**
   * Añade una intención vacía.
   */
  function nuevaIntencion() {
    const intencionNueva: Intent = { name: '', target: '', sticky: false };
    const intenciones = [...nodo.data.intents, intencionNueva];
    updateNodeData(nodo.id, { intents: intenciones });
  }

  // Se crea una opción por cada nodo al que se puede enviar el mensaje
  const opcionesDestino: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.id === nodo.id) { // No se puede redirigir el mensaje a sí mismo
      continue;
    }
    opcionesDestino.push(
      <option key={otroNodo.id} value={otroNodo.id}>{otroNodo.data.name}</option>
    );
  }

  // Se crea una recuadro por cada intención
  const cuadroIntenciones: ReactElement[] = [];
  for (const [posicion, intencion] of nodo.data.intents.entries()) {
    cuadroIntenciones.push(
      <div key={posicion} className="right-panel-tarjeta">
        <div className="right-panel-fila">
          <input
            value={intencion.name}
            placeholder="Nombre de la intención"
            onChange={(evento) => cambiarIntencion(posicion, { name: evento.target.value })}
          />
          <button onClick={() => borrarIntencion(posicion)}>✕</button>
        </div>

        {/* Nodo al que se redirige el mensaje */}
        <label className="right-panel-campo">
          Nodo destino
          <select
            value={intencion.target}
            onChange={(evento) => cambiarIntencion(posicion, { target: evento.target.value })}
          >
            <option value=""></option>
            {opcionesDestino}
          </select>
        </label>

        {/* sticky_intentions */}
        <label className="right-panel-check">
          <input
            type="checkbox"
            checked={intencion.sticky}
            onChange={(evento) => cambiarIntencion(posicion, { sticky: evento.target.checked })}
          />
          Sticky (mantener el proceso entre mensajes)
        </label>
      </div>
    );
  }

  return (
    <>
      {/* intents y sticky_intentions */}
      <div className="right-panel-seccion">Intenciones</div>

      {cuadroIntenciones}

      <button className="right-panel-boton" onClick={nuevaIntencion}>Añadir intención</button>

      {/* default */}
      <div className="right-panel-seccion">Intención por defecto</div>

      <label className="right-panel-campo">
        Nodo al que se envían los mensajes si no se identifica ninguna intención
        <select
          value={nodo.data.default}
          onChange={(evento) => updateNodeData(nodo.id, { default: evento.target.value })}
        >
          <option value=""></option>
          {opcionesDestino}
        </select>
      </label>
    </>
  );
}

// ------------------------------------------------------
// Nodos de acción
// ------------------------------------------------------

// Properties que recibe la sección de los nodos de acción
type SeccionAccionProps = {
  nodo: ActionNode;         // Nodo de acción seleccionado
  nodos: CustomNode[];      // Nodos del lienzo
  camposEstado: string[];   // Campos extra del estado
};

/**
 * Zona del panel para editar la action, los resets y los clear_intent.
 *
 * Args:
 *     nodo: nodo de acción seleccionado.
 *     nodos: nodos del lienzo.
 *     camposEstado: campos extra del estado.
 */
function SeccionAccion({ nodo, nodos, camposEstado }: SeccionAccionProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  return (
    <>
      {/* action */}
      <div className="right-panel-seccion">Función de acción</div>

      <label className="right-panel-campo">
        Cuerpo de la función (recibe el estado en state y devuelve el texto con el que responde el nodo)
        <textarea
          className="right-panel-codigo"
          value={nodo.data.action}
          spellCheck={false}    // No busca faltas de ortografía
          onChange={(evento) => updateNodeData(nodo.id, { action: evento.target.value })}
        />
      </label>

      {/* resets */}
      <div className="right-panel-seccion">Campos que se modifican al salir</div>

      <ListaCampoValor
        lista={nodo.data.resets}
        camposEstado={camposEstado}
        guardar={(resets) => updateNodeData(nodo.id, { resets: resets })}
      />

      {/* clear_intent */}
      <div className="right-panel-seccion">Borrar la sticky intention de</div>

      <CasillasClearIntent
        seleccionados={nodo.data.clearIntent}
        nodos={nodos}
        guardar={(clearIntent) => updateNodeData(nodo.id, { clearIntent: clearIntent })}
      />
    </>
  );
}

// ------------------------------------------------------
// Componentes auxiliares
// ------------------------------------------------------

/**
 * Devuelve una copia de la lista con el elemento añadido o quitado.
 *
 * Args:
 *     lista: elementos marcados.
 *     elemento: elemento cuya casilla ha cambiado.
 *     marcar: si True se añade, si False se quita.
 *
 * Returns:
 *     string[]: elementos marcados después del cambio.
 */
function cambiarSeleccion(lista: string[], elemento: string, marcar: boolean): string[] {
  if (marcar) {
    return [...lista, elemento];
  }
  return lista.filter((otroElemento) => otroElemento !== elemento);   // Lista nueva sin ese elemento
}

// Properties que recibe la lista de campos y valores
type ListaCampoValorProps = {
  lista: FieldValue[];                        // Asignaciones de un valor a un campo del estado
  camposEstado: string[];                     // Campos extra del estado
  guardar: (lista: FieldValue[]) => void;     // Función para guardar la lista nueva en el nodo
};

/**
 * Lista de campos del estado y el valor que se les asigna.
 *
 * Args:
 *     lista: asignaciones de un valor a un campo del estado.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar la lista nueva en el nodo.
 */
function ListaCampoValor({ lista, camposEstado, guardar }: ListaCampoValorProps) {
  /**
   * Cambia una asignación.
   *
   * Args:
   *     posicion: posición de la asignación en la lista.
   *     cambios: campos que cambian y su nuevo valor.
   */
  function cambiarAsignacion(posicion: number, cambios: Partial<FieldValue>) {
    const listaNueva = [...lista];
    listaNueva[posicion] = { ...listaNueva[posicion], ...cambios };   // Copia de la asignación con los campos de cambios sobrescritos
    guardar(listaNueva);
  }

  /**
   * Borra una asignación.
   *
   * Args:
   *     posicion: posición de la asignación en la lista.
   */
  function borrarAsignacion(posicion: number) {
    const listaNueva = [...lista];
    listaNueva.splice(posicion, 1);   // Se borra 1 elemento a partir de posicion
    guardar(listaNueva);
  }

  /**
   * Añade una asignación sin campo y con valor None.
   */
  function nuevaAsignacion() {
    const asignacionNueva: FieldValue = { field: '', value: 'None' };
    const listaNueva = [...lista, asignacionNueva];
    guardar(listaNueva);
  }

  // Se crea una opción por cada campo extra del estado
  const opcionesCampos: ReactElement[] = [];
  for (const campo of camposElegibles(camposEstado)) {
    opcionesCampos.push(
      <option key={campo} value={campo}>{campo}</option>
    );
  }

  // Se crea una fila por cada asignación
  const filas: ReactElement[] = [];
  for (const [posicion, asignacion] of lista.entries()) {
    filas.push(
      <div key={posicion} className="right-panel-fila">
        <select
          value={asignacion.field}
          onChange={(evento) => cambiarAsignacion(posicion, { field: evento.target.value })}
        >
          <option value=""></option>
          {opcionesCampos}
        </select>
        <input
          value={asignacion.value}
          placeholder="Valor"
          onChange={(evento) => cambiarAsignacion(posicion, { value: evento.target.value })}
        />
        <button onClick={() => borrarAsignacion(posicion)}>✕</button>
      </div>
    );
  }

  return (
    <>
      {filas}
      <button className="right-panel-boton" onClick={nuevaAsignacion}>Añadir campo</button>
    </>
  );
}

// Properties que reciben las casillas de los campos del estado
type CasillasCamposEstadoProps = {
  seleccionados: string[];                    // Nombres de los campos marcados
  camposEstado: string[];                     // Campos extra del estado
  guardar: (seleccionados: string[]) => void; // Función para guardar los campos marcados en el nodo
};

/**
 * Una casilla por cada campo extra del estado.
 *
 * Args:
 *     seleccionados: nombres de los campos marcados.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar los campos marcados en el nodo.
 */
function CasillasCamposEstado({ seleccionados, camposEstado, guardar }: CasillasCamposEstadoProps) {
  // Se crea una casilla por cada campo del estado
  const casillas: ReactElement[] = [];
  for (const campo of camposElegibles(camposEstado)) {
    casillas.push(
      <label key={campo} className="right-panel-check">
        <input
          type="checkbox"
          checked={seleccionados.includes(campo)}
          onChange={(evento) => guardar(cambiarSeleccion(seleccionados, campo, evento.target.checked))}
        />
        {campo}
      </label>
    );
  }

  // Se muestra un texto si no hay campos
  if (casillas.length === 0) {
    return <div className="right-panel-vacio">No hay campos del estado en la configuración del bot</div>;
  }

  return <>{casillas}</>;
}

// Properties que reciben las casillas de clear_intent
type CasillasClearIntentProps = {
  seleccionados: string[];                    // id de los intent_node marcados
  nodos: CustomNode[];                        // Nodos del lienzo
  guardar: (seleccionados: string[]) => void; // Función para guardar los intent_node marcados en el nodo
};

/**
 * Una casilla por cada intent_node del lienzo.
 *
 * Args:
 *     seleccionados: id de los intent_node marcados.
 *     nodos: nodos del lienzo.
 *     guardar: función para guardar los intent_node marcados en el nodo.
 */
function CasillasClearIntent({ seleccionados, nodos, guardar }: CasillasClearIntentProps) {
  // Se crea una casilla por cada intent_node
  const casillas: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.type !== 'intent') {
      continue;   // Sólo los intent_node tienen sticky_intentions
    }
    casillas.push(
      <label key={otroNodo.id} className="right-panel-check">
        <input
          type="checkbox"
          checked={seleccionados.includes(otroNodo.id)}
          onChange={(evento) => guardar(cambiarSeleccion(seleccionados, otroNodo.id, evento.target.checked))}
        />
        {otroNodo.data.name}
      </label>
    );
  }

  // Se muestra un texto si no hay intent_node
  if (casillas.length === 0) {
    return <div className="right-panel-vacio">No hay nodos de intención en el lienzo</div>;
  }

  return <>{casillas}</>;
}
