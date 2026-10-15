/**
 * En este archivo se define el panel de la derecha que permite editar los parámetros del nodo seleccionado.
 */

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import type { CustomNode, IntentNode, Intencion } from './nodos.tsx';
import './PropertiesPanel.css';

// Properties que recibe el panel
type PropertiesPanel = {
  nodo: CustomNode;       // Nodo seleccionado cuyos parámetros se editan
  nodos: CustomNode[];    // Nodos del lienzo
};

/**
 * Panel con los parámetros del nodo seleccionado.
 *
 * Args:
 *     nodo: nodo seleccionado.
 *     nodos: nodos del lienzo.
 */
export function PanelPropiedades({ nodo, nodos }: PropertiesPanel) {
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
    </aside>
  );
}

// ------------------------------------------------------
// Sección de los nodos de intención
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
