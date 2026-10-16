/**
 * En este archivo se define el panel de la derecha que permite editar los parámetros del nodo seleccionado.
 */

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import type { ActionNode, CustomNode, IntentNode, Intencion, Reset } from './nodos.tsx';
import './PropertiesPanel.css';

// Properties que recibe el panel
type PropertiesPanel = {
  nodo: CustomNode;         // Nodo seleccionado cuyos parámetros se editan
  nodos: CustomNode[];      // Nodos del lienzo
  camposEstado: string[];   // Campos extra del estado
};

/**
 * Panel con los parámetros del nodo seleccionado.
 *
 * Args:
 *     nodo: nodo seleccionado.
 *     nodos: nodos del lienzo.
 *     camposEstado: campos extra del estado.
 */
export function PanelPropiedades({ nodo, nodos, camposEstado }: PropertiesPanel) {
  // Función de React Flow para cambiar los datos de un nodo (sólo cambia los campos que se le pasan, el resto se mantienen)
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Cambia el nombre del nodo.
   *
   * Args:
   *     nombreNuevo: nuevo nombre que se le va a asignar.
   */
  function cambiarNombre(nombreNuevo: string) {
    updateNodeData(nodo.id, { name: nombreNuevo });
  }

  /**
   * Cambia el prompt del nodo.
   *
   * Args:
   *     promptNuevo: nuevo prompt que se le va a asignar.
   */
  function cambiarPrompt(promptNuevo: string) {
    updateNodeData(nodo.id, { prompt: promptNuevo });
  }

  return (
    <aside className="panel-propiedades">
      <div className="panel-propiedades-titulo">Propiedades</div>

      {/* name (todos los nodos) */}
      <label className="panel-propiedades-campo">
        Nombre
        <input
          value={nodo.data.name}
          onChange={(evento) => cambiarNombre(evento.target.value)}
        />
      </label>

      {/* prompt (sólo nodos chatbot y de intención) */}
      {(nodo.type === 'chatbot' || nodo.type === 'intent')
      && (<label className="panel-propiedades-campo">
          Prompt
          <textarea
            value={nodo.data.prompt}
            onChange={(evento) => cambiarPrompt(evento.target.value)}
          />
        </label>
      )}

      {/* Si es un nodo de intención */}
      {nodo.type === 'intent' && <SeccionIntenciones nodo={nodo} nodos={nodos} />}

      {/* Si es un nodo de acción */}
      {nodo.type === 'action' && <SeccionAccion nodo={nodo} nodos={nodos} camposEstado={camposEstado} />}
    </aside>
  );
}

// ------------------------------------------------------
// Nodos de intención
// ------------------------------------------------------

// Properties que recibe la sección de las intenciones
type PropertiesSeccionIntenciones = {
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
function SeccionIntenciones({ nodo, nodos }: PropertiesSeccionIntenciones) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Cambia los campos de una intención.
   *
   * Args:
   *     posicion: posición de la intención en la lista.
   *     cambios: campos que cambian y su nuevo valor.
   */
  function cambiarIntencion(posicion: number, cambios: Partial<Intencion>) {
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
    const intencionNueva: Intencion = { name: '', target: '', sticky: false };
    const intenciones = [...nodo.data.intents, intencionNueva];
    updateNodeData(nodo.id, { intents: intenciones });
  }

  /**
   * Cambia el nodo por defecto.
   *
   * Args:
   *     idNodo: id del nuevo nodo por defecto.
   */
  function cambiarDefault(idNodo: string) {
    updateNodeData(nodo.id, { default: idNodo });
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
      <div key={posicion} className="panel-propiedades-tarjeta">
        <div className="panel-propiedades-fila">
          <input
            value={intencion.name}
            placeholder="Nombre de la intención"
            onChange={(evento) => cambiarIntencion(posicion, { name: evento.target.value })}
          />
          <button onClick={() => borrarIntencion(posicion)}>✕</button>
        </div>

        {/* Nodo al que se redirige el mensaje */}
        <label className="panel-propiedades-campo">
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
        <label className="panel-propiedades-check">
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
      <div className="panel-propiedades-seccion">Intenciones</div>

      {cuadroIntenciones}

      <button className="panel-propiedades-boton" onClick={nuevaIntencion}>Añadir intención</button>

      {/* default */}
      <div className="panel-propiedades-seccion">Intención por defecto</div>

      <label className="panel-propiedades-campo">
        Nodo al que se envían los mensajes si no se identifica ninguna intención
        <select
          value={nodo.data.default}
          onChange={(evento) => cambiarDefault(evento.target.value)}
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
type PropertiesSeccionAccion = {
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
function SeccionAccion({ nodo, nodos, camposEstado }: PropertiesSeccionAccion) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Cambia el cuerpo de la función de acción.
   *
   * Args:
   *     nuevoCodigo: código Python que ha escrito el usuario.
   */
  function cambiarAccion(nuevoCodigo: string) {
    updateNodeData(nodo.id, { action: nuevoCodigo });
  }

  /**
   * Cambia los campos de un reset.
   *
   * Args:
   *     posicion: posición del reset en la lista.
   *     cambios: campos que cambian y su nuevo valor.
   */
  function cambiarReset(posicion: number, cambios: Partial<Reset>) {
    const resets = [...nodo.data.resets];
    resets[posicion] = { ...resets[posicion], ...cambios };   // Copia del reset con los campos de cambios sobrescritos
    updateNodeData(nodo.id, { resets: resets });
  }

  /**
   * Borra un reset.
   *
   * Args:
   *     posicion: posición del reset en la lista.
   */
  function borrarReset(posicion: number) {
    const resets = [...nodo.data.resets];
    resets.splice(posicion, 1);   // Se borra 1 elemento a partir de posicion
    updateNodeData(nodo.id, { resets: resets });
  }

  /**
   * Añade un reset sin campo y con valor None.
   */
  function nuevoReset() {
    const resetNuevo: Reset = { field: '', value: 'None' };
    const resets = [...nodo.data.resets, resetNuevo];
    updateNodeData(nodo.id, { resets: resets });
  }

  /**
   * Añade o quita un clear_intent.
   *
   * Args:
   *     idNodoIntencion: id del nodo de intención.
   *     anyadir: si True se añade, si False se quita.
   */
  function cambiarClearIntent(idNodoIntencion: string, anyadir: boolean) {
    let clearIntent: string[];
    if (anyadir) {
      clearIntent = [...nodo.data.clearIntent, idNodoIntencion];
    } else {
      clearIntent = nodo.data.clearIntent.filter((id) => id !== idNodoIntencion);   // Lista nueva sin ese id
    }
    updateNodeData(nodo.id, { clearIntent: clearIntent });
  }

  // Se crea una opción por cada campo extra del estado
  const opcionesCampos: ReactElement[] = [];
  for (const campo of camposEstado) {
    if (!campo) { // Se sigue si no tiene nombre
      continue;
    }
    opcionesCampos.push(
      <option key={campo} value={campo}>{campo}</option>
    );
  }

  // Se crea una fila por cada reset
  const filasResets: ReactElement[] = [];
  for (const [posicion, reset] of nodo.data.resets.entries()) {
    filasResets.push(
      <div key={posicion} className="panel-propiedades-fila">
        <select
          value={reset.field}
          onChange={(evento) => cambiarReset(posicion, { field: evento.target.value })}
        >
          <option value=""></option>
          {opcionesCampos}
        </select>
        <input
          value={reset.value}
          placeholder="Valor"
          onChange={(evento) => cambiarReset(posicion, { value: evento.target.value })}
        />
        <button onClick={() => borrarReset(posicion)}>✕</button>
      </div>
    );
  }

  // Se crea una casilla por cada intent_node
  const casillasClearIntent: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.type !== 'intent') {
      continue;   // Sólo los intent_node tienen sticky_intentions
    }
    casillasClearIntent.push(
      <label key={otroNodo.id} className="panel-propiedades-check">
        <input
          type="checkbox"
          checked={nodo.data.clearIntent.includes(otroNodo.id)}
          onChange={(evento) => cambiarClearIntent(otroNodo.id, evento.target.checked)}
        />
        {otroNodo.data.name}
      </label>
    );
  }

  // Se muestra un texto si no hay intent_node
  let contenidoClearIntent: ReactElement | ReactElement[];
  if (casillasClearIntent.length > 0) {
    contenidoClearIntent = casillasClearIntent;
  } else {
    contenidoClearIntent = <div className="panel-propiedades-vacio">No hay nodos de intención en el lienzo</div>;
  }

  return (
    <>
      {/* action */}
      <div className="panel-propiedades-seccion">Función de acción</div>

      <label className="panel-propiedades-campo">
        Cuerpo de la función (recibe el estado en state y devuelve el texto con el que responde el nodo)
        <textarea
          className="panel-propiedades-codigo"
          value={nodo.data.action}
          spellCheck={false}    // No busca faltas de ortografía
          onChange={(evento) => cambiarAccion(evento.target.value)}
        />
      </label>

      {/* resets */}
      <div className="panel-propiedades-seccion">Campos que se modifican al salir</div>

      {filasResets}

      <button className="panel-propiedades-boton" onClick={nuevoReset}>Añadir campo</button>

      {/* clear_intent */}
      <div className="panel-propiedades-seccion">Borrar la sticky intention de</div>

      {contenidoClearIntent}
    </>
  );
}
