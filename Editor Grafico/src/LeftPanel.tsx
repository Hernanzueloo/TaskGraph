/**
 * En este archivo se define la barra lateral de la izquierda, con los bloques que se pueden arrastrar al lienzo para crear nodos,
 * y la lista de herramientas creadas + un sistema para crearlas.
 * App.tsx crea el nodo al soltar un bloque sobre el lienzo.
 */


import { useState } from 'react';
import type { DragEvent, ReactElement } from 'react';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool } from './Tools.ts';
import './Nodes.css';
import './LeftPanel.css';

// Properties que recibe el panel
type PropertiesLeftPanel = {
  herramientas: Tool[];                          // Herramientas creadas
  idHerramientaSeleccionada: string;             // id de la herramienta seleccionada
  seleccionarHerramienta: (id: string) => void;  // Función para seleccionar una herramienta
  nuevaHerramienta: (tipo: string) => void;      // Función para crear una herramienta
};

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
 *
 * Args:
 *     herramientas: herramientas creadas.
 *     idHerramientaSeleccionada: id de la herramienta seleccionada.
 *     seleccionarHerramienta: función para seleccionar una herramienta.
 *     nuevaHerramienta: función para crear una herramienta.
 */
export function LeftPanel({ herramientas, idHerramientaSeleccionada, seleccionarHerramienta, nuevaHerramienta }: PropertiesLeftPanel) {
  // Tipo de herramienta elegido en la lista desplegable para crear una nueva
  const [tipoNuevo, setTipoNuevo] = useState('save');

  // Creación de la lista desplegable de tipos de herramientas
  const opcionesTipos: ReactElement[] = [];
  for (const tipo of TOOL_TYPES) {
    opcionesTipos.push(
      <option key={tipo.tipo} value={tipo.tipo}>{tipo.texto}</option>
    );
  }

  // Creación de los elementos de la lista de herramientas
  const elementosHerramientas: ReactElement[] = [];
  for (const herramienta of herramientas) {
    let clase = 'left-panel-herramienta';
    if (herramienta.id === idHerramientaSeleccionada) {
      clase = clase + ' left-panel-herramienta-seleccionada';
    }

    elementosHerramientas.push(
      <div key={herramienta.id} className={clase} onClick={() => seleccionarHerramienta(herramienta.id)}>
        <span className="left-panel-herramienta-nombre">{herramienta.name}</span>
        <span className="left-panel-herramienta-tipo">{herramienta.type}</span>
      </div>
    );
  }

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

      {/* Herramientas */}
      <div className="left-panel-titulo">Herramientas</div>

      {/* Lista de herramientas creadas */}
      <div className="left-panel-lista">
        {elementosHerramientas}
        {herramientas.length === 0 && <div className="left-panel-vacio">Todavía no hay herramientas</div>}
      </div>

      {/* Creación de una herramienta nueva */}
      <select
        className="left-panel-crear-tipo"
        value={tipoNuevo}
        onChange={(evento) => setTipoNuevo(evento.target.value)}
      >
        {opcionesTipos}
      </select>
      <button className="left-panel-crear-boton" onClick={() => nuevaHerramienta(tipoNuevo)}>Añadir herramienta</button>
    </div>
  );
}
