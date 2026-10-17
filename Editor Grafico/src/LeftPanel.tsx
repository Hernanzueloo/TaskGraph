/**
 * En este archivo se define la barra lateral de la izquierda, con los bloques que se pueden arrastrar al lienzo para crear nodos.
 * App.tsx crea el nodo al soltar un bloque sobre el lienzo.
 */

import type { DragEvent } from 'react';
import './nodos.css';
import './LeftPanel.css';

/**
 * Se ejecuta cuando el usuario empieza a arrastrar un bloque.
 * Guarda el tipo del bloque en el arrastre para que el lienzo sepa qué nodo crear al soltarlo.
 *
 * Args:
 *     evento: información del arrastre.
 *     tipo: tipo de nodo del bloque arrastrado.
 */
function alArrastrar(evento: DragEvent<HTMLDivElement>, tipo: string) {
  evento.dataTransfer.setData('application/reactflow', tipo);   // Guarda el tipo de nodo en 'application/reactflow'
  evento.dataTransfer.effectAllowed = 'move';                   // Icono del ratón mientras se arrastra
}

/**
 * Barra lateral izquierda.
 */
export function LeftPanel() {
  return (
    <div className="left-panel">
      <div className="left-panel-titulo">Nodos</div>

      {/* Bloque para crear un nodo chatbot */}
      <div
        className="nodo nodo-chatbot left-panel-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'chatbot')}
      >
        Chatbot
      </div>

      {/* Bloque para crear un nodo de intención */}
      <div
        className="nodo nodo-intent left-panel-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'intent')}
      >
        Intención
      </div>

      {/* Bloque para crear un nodo de acción */}
      <div
        className="nodo nodo-action left-panel-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'action')}
      >
        Acción
      </div>

      {/* Bloque para crear un nodo subchatbot */}
      <div
        className="nodo nodo-bot left-panel-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'bot')}
      >
        Subchatbot
      </div>
    </div>
  );
}
