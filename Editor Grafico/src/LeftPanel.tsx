/**
 * En este archivo se define la barra lateral de la izquierda, con los bloques que se pueden arrastrar al lienzo para crear nodos,
 * App.tsx crea el nodo al soltar un bloque sobre el lienzo.
 */


import { useState } from 'react';
import type { ReactElement } from 'react';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './Nodes.css';
import './LeftPanel.css';

// Properties que recibe el panel
type LeftPanelProps = {
  herramientas: Tool[];                                // Herramientas creadas
  idHerramientaSeleccionada: string;                   // id de la herramienta seleccionada
  seleccionarHerramienta: (id: string) => void;        // Función para seleccionar una herramienta
  nuevaHerramienta: (tipo: string) => void;            // Función para crear una herramienta
  bases: KnowledgeBase[];                              // Bases de conocimiento creadas
  idBaseSeleccionada: string;                          // id de la base seleccionada
  seleccionarBase: (id: string) => void;               // Función para seleccionar una base
  nuevaBase: () => void;                               // Función para crear una base
};

/**
 * Barra lateral izquierda.
 *
 * Args:
 *     herramientas: herramientas creadas.
 *     idHerramientaSeleccionada: id de la herramienta seleccionada.
 *     seleccionarHerramienta: función para seleccionar una herramienta.
 *     nuevaHerramienta: función para crear una herramienta.
 *     bases: bases de conocimiento creadas.
 *     idBaseSeleccionada: id de la base de conocimiento seleccionada.
 *     seleccionarBase: función para seleccionar una base de conocimiento.
 *     nuevaBase: función para crear una base de conocimiento.
 */
export function LeftPanel({
  herramientas,
  idHerramientaSeleccionada,
  seleccionarHerramienta,
  nuevaHerramienta,
  bases,
  idBaseSeleccionada,
  seleccionarBase,
  nuevaBase,
}: LeftPanelProps) {
  // Tipo de la herramienta elegido en la lista desplegable para crear una nueva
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
    let clase = 'left-panel-elemento';
    if (herramienta.id === idHerramientaSeleccionada) {
      clase = clase + ' left-panel-elemento-seleccionado';
    }

    elementosHerramientas.push(
      <div key={herramienta.id} className={clase} onClick={() => seleccionarHerramienta(herramienta.id)}>
        <span className="left-panel-elemento-nombre">{herramienta.name}</span>
        <span className="left-panel-elemento-tipo">{herramienta.type}</span>
      </div>
    );
  }

  // Creación de los elementos de la lista de bases
  const elementosBases: ReactElement[] = [];
  for (const base of bases) {
    let clase = 'left-panel-elemento';
    if (base.id === idBaseSeleccionada) {
      clase = clase + ' left-panel-elemento-seleccionado';
    }

    elementosBases.push(
      <div key={base.id} className={clase} onClick={() => seleccionarBase(base.id)}>
        <span className="left-panel-elemento-nombre">{base.name}</span>
        <span className="left-panel-elemento-tipo">{base.provider}</span>
      </div>
    );
  }

  return (
    <div className="left-panel">
      <div className="left-panel-titulo">Nodos</div>

      {/* Al empezar a arrastrar un bloque se guarda su tipo en 'application/tipoNodo' */}

      {/* Bloque para crear un nodo chatbot */}
      <div
        className="nodo nodo-chatbot left-panel-bloque"
        draggable
        onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'chatbot')}
      >
        Chatbot node
      </div>

      {/* Bloque para crear un nodo de intención */}
      <div
        className="nodo nodo-intent left-panel-bloque"
        draggable
        onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'intent')}
      >
        Intención
      </div>

      {/* Bloque para crear un nodo de acción */}
      <div
        className="nodo nodo-action left-panel-bloque"
        draggable
        onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'action')}
      >
        Acción
      </div>

      {/* Bloque para crear un nodo subchatbot */}
      <div
        className="nodo nodo-bot left-panel-bloque"
        draggable
        onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'bot')}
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

      {/* Bases de conocimiento */}
      <div className="left-panel-titulo">Bases de conocimiento</div>

      {/* Lista de bases de conocimiento creadas */}
      <div className="left-panel-lista">
        {elementosBases}
        {bases.length === 0 && <div className="left-panel-vacio">Todavía no hay bases de conocimiento</div>}
      </div>

      {/* Creación de una base de conocimiento nueva */}
      <button className="left-panel-crear-boton" onClick={() => nuevaBase()}>Añadir base de conocimiento</button>
    </div>
  );
}
