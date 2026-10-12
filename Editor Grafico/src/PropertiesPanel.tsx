/**
 * En este archivo se define el panel de la derecha que permite editar los parámetros del nodo seleccionado.
 */

import { useReactFlow } from '@xyflow/react';
import type { CustomNode } from './nodos.tsx';
import './PropertiesPanel.css';

// Properties que recibe el panel
type PropertiesPanel = {
  nodo: CustomNode;   // Nodo seleccionado cuyos parámetros se editan
};

/**
 * Panel con los parámetros del nodo seleccionado.
 *
 * Args:
 *     nodo: nodo seleccionado.
 */
export function PanelPropiedades({ nodo }: PropertiesPanel) {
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
    </aside>
  );
}
