/**
 * En este archivo se define el panel de la derecha que permite editar los parámetros del nodo seleccionado.
 */

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import { camposValid } from './BotConfig.ts';
import type { ActionNode, ChatbotNode, CustomNode, FieldValue, Intent, IntentNode } from './Nodes.tsx';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './RightPanel.css';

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
        <SectionChatbot
          nodo={nodo}
          nodos={nodos}
          camposEstado={camposEstado}
          herramientas={herramientas}
          bases={bases}
        />
      )}

      {/* Si es un nodo de intención */}
      {nodo.type === 'intent' && <SectionIntents nodo={nodo} nodos={nodos} />}

      {/* Si es un nodo de acción */}
      {nodo.type === 'action' && <SectionAccion nodo={nodo} nodos={nodos} camposEstado={camposEstado} />}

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

          <BloqueClearIntent
            selecs={nodo.data.clearIntent}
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

type SectionChatbotProps = {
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
function SectionChatbot({ nodo, nodos, camposEstado, herramientas, bases }: SectionChatbotProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;
  
  const bloqueHerramientas: ReactElement[] = [];
  for (const herramienta of herramientas) {
    bloqueHerramientas.push(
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

      {bloqueHerramientas}
      {herramientas.length === 0 && <div className="right-panel-empty">No hay herramientas creadas</div>}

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

      <BloqueCamposEstado
        selecs={nodo.data.requiredFields}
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

      {bases.length === 0 && <div className="right-panel-empty">No hay bases de conocimiento creadas</div>}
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

      <BloqueClearIntent
        selecs={nodo.data.clearIntent}
        nodos={nodos}
        guardar={(clearIntent) => updateNodeData(nodo.id, { clearIntent: clearIntent })}
      />
    </>
  );
}

// ------------------------------------------------------
// Nodos de intención
// ------------------------------------------------------

type SectionIntentsProps = {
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
function SectionIntents({ nodo, nodos }: SectionIntentsProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Cambia los campos de una intención.
   *
   * Args:
   *     posicion: posición de la intención en la lista.
   *     cambios: campos que cambian y su nuevo valor.
   */
  function cambiarIntent(posicion: number, cambios: Partial<Intent>) {
    const intents = [...nodo.data.intents];
    intents[posicion] = { ...intents[posicion], ...cambios };
    updateNodeData(nodo.id, { intents: intents });
  }

  /**
   * Borra una intención.
   *
   * Args:
   *     posicion: posición de la intención en la lista.
   */
  function borrarIntent(posicion: number) {
    const intents = [...nodo.data.intents];
    intents.splice(posicion, 1);
    updateNodeData(nodo.id, { intents: intents });
  }

  /**
   * Añade una intención vacía.
   */
  function newIntent() {
    const intentNew: Intent = { name: '', target: '', sticky: false };
    const intents = [...nodo.data.intents, intentNew];
    updateNodeData(nodo.id, { intents: intents });
  }

  // Se crea una opción por cada nodo al que se puede enviar el mensaje
  const opcionesDestino: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.id === nodo.id) {
      continue;
    }
    opcionesDestino.push(
      <option key={otroNodo.id} value={otroNodo.id}>{otroNodo.data.name}</option>
    );
  }

  // Se crea una recuadro por cada intención
  const bloqueIntents: ReactElement[] = [];
  for (const [posicion, intent] of nodo.data.intents.entries()) {
    bloqueIntents.push(
      <div key={posicion} className="right-panel-tarjeta">
        <div className="right-panel-fila">
          <input
            value={intent.name}
            placeholder="Nombre de la intención"
            onChange={(evento) => cambiarIntent(posicion, { name: evento.target.value })}
          />
          <button onClick={() => borrarIntent(posicion)}>✕</button>
        </div>

        {/* Nodo al que se redirige el mensaje */}
        <label className="right-panel-campo">
          Nodo destino
          <select
            value={intent.target}
            onChange={(evento) => cambiarIntent(posicion, { target: evento.target.value })}
          >
            <option value=""></option>
            {opcionesDestino}
          </select>
        </label>

        {/* sticky_intentions */}
        <label className="right-panel-check">
          <input
            type="checkbox"
            checked={intent.sticky}
            onChange={(evento) => cambiarIntent(posicion, { sticky: evento.target.checked })}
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

      {bloqueIntents}

      <button className="right-panel-boton" onClick={newIntent}>Añadir intención</button>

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

type SectionAccionProps = {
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
function SectionAccion({ nodo, nodos, camposEstado }: SectionAccionProps) {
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
          spellCheck={false}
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

      <BloqueClearIntent
        selecs={nodo.data.clearIntent}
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
  return lista.filter((otroElemento) => otroElemento !== elemento);
}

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
    const listaNew = [...lista];
    listaNew[posicion] = { ...listaNew[posicion], ...cambios };
    guardar(listaNew);
  }

  /**
   * Borra una asignación.
   *
   * Args:
   *     posicion: posición de la asignación en la lista.
   */
  function borrarAsignacion(posicion: number) {
    const listaNew = [...lista];
    listaNew.splice(posicion, 1);
    guardar(listaNew);
  }

  /**
   * Añade una asignación sin campo y con valor None.
   */
  function newAsignacion() {
    const asignacionNew: FieldValue = { field: '', value: 'None' };
    const listaNew = [...lista, asignacionNew];
    guardar(listaNew);
  }

  // Se crea una opción por cada campo extra del estado
  const opcionesCampos: ReactElement[] = [];
  for (const campo of camposValid(camposEstado)) {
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
      <button className="right-panel-boton" onClick={newAsignacion}>Añadir campo</button>
    </>
  );
}

type BloqueCamposEstadoProps = {
  selecs: string[];                    // Nombres de los campos marcados
  camposEstado: string[];                     // Campos extra del estado
  guardar: (selecs: string[]) => void; // Función para guardar los campos marcados en el nodo
};

/**
 * Una casilla por cada campo extra del estado.
 *
 * Args:
 *     selecs: nombres de los campos marcados.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar los campos marcados en el nodo.
 */
function BloqueCamposEstado({ selecs, camposEstado, guardar }: BloqueCamposEstadoProps) {
  // Se crea una casilla por cada campo del estado
  const bloque: ReactElement[] = [];
  for (const campo of camposValid(camposEstado)) {
    bloque.push(
      <label key={campo} className="right-panel-check">
        <input
          type="checkbox"
          checked={selecs.includes(campo)}
          onChange={(evento) => guardar(cambiarSeleccion(selecs, campo, evento.target.checked))}
        />
        {campo}
      </label>
    );
  }

  if (bloque.length === 0) {
    return <div className="right-panel-empty">No hay campos del estado en la configuración del bot</div>;
  }

  return <>{bloque}</>;
}

type BloqueClearIntentProps = {
  selecs: string[];                    // id de los intent_node marcados
  nodos: CustomNode[];                        // Nodos del lienzo
  guardar: (selecs: string[]) => void; // Función para guardar los intent_node marcados en el nodo
};

/**
 * Una casilla por cada intent_node del lienzo.
 *
 * Args:
 *     selecs: id de los intent_node marcados.
 *     nodos: nodos del lienzo.
 *     guardar: función para guardar los intent_node marcados en el nodo.
 */
function BloqueClearIntent({ selecs, nodos, guardar }: BloqueClearIntentProps) {
  // Se crea una casilla por cada intent_node
  const bloque: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.type !== 'intent') {
      continue;   // Sólo los intent_node tienen sticky_intentions
    }
    bloque.push(
      <label key={otroNodo.id} className="right-panel-check">
        <input
          type="checkbox"
          checked={selecs.includes(otroNodo.id)}
          onChange={(evento) => guardar(cambiarSeleccion(selecs, otroNodo.id, evento.target.checked))}
        />
        {otroNodo.data.name}
      </label>
    );
  }

  if (bloque.length === 0) {
    return <div className="right-panel-empty">No hay nodos de intención en el lienzo</div>;
  }

  return <>{bloque}</>;
}
