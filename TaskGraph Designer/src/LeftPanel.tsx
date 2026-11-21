// Barra lateral izquierda: bloques para arrastrar al lienzo (App.tsx crea el nodo al soltarlo), lista de herramientas y lista de bases de conocimiento.

import { useState } from 'react';
import type { ReactElement } from 'react';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './Nodes.css';
import './LeftPanel.css';

type LeftPanelProps = {
  herramientas: Tool[];
  idHerramientaSelec: string;
  seleccionarHerramienta: (id: string) => void;
  newHerramienta: (tipo: string) => void;
  bases: KnowledgeBase[];
  idBaseSelec: string;
  seleccionarBase: (id: string) => void;
  newBase: () => void;
};

export function LeftPanel({
  herramientas,
  idHerramientaSelec,
  seleccionarHerramienta,
  newHerramienta,
  bases,
  idBaseSelec,
  seleccionarBase,
  newBase,
}: LeftPanelProps) {
  // Tipo elegido en el desplegable para la próxima herramienta
  const [tipoNew, setTipoNew] = useState('save');

  const opcionesTipos: ReactElement[] = [];
  for (const tipo of TOOL_TYPES) {
    opcionesTipos.push(
      <option key={tipo.tipo} value={tipo.tipo}>{tipo.texto}</option>
    );
  }

  const elementosHerramientas: ReactElement[] = [];
  for (const herramienta of herramientas) {
    let clase = 'left-panel-elemento';
    if (herramienta.id === idHerramientaSelec) {
      clase = clase + ' left-panel-elemento-selec';
    }

    elementosHerramientas.push(
      <div key={herramienta.id} className={clase} onClick={() => seleccionarHerramienta(herramienta.id)}>
        <span className="left-panel-elemento-nombre">{herramienta.name}</span>
        <span className="left-panel-elemento-tipo">{herramienta.type}</span>
      </div>
    );
  }

  const elementosBases: ReactElement[] = [];
  for (const base of bases) {
    let clase = 'left-panel-elemento';
    if (base.id === idBaseSelec) {
      clase = clase + ' left-panel-elemento-selec';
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
      <div className="left-panel-bloques">
        <div
          className="nodo nodo-chatbot left-panel-bloque"
          draggable
          onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'chatbot')}
        >
          Chatbot node
        </div>

        <div
          className="nodo nodo-intent left-panel-bloque"
          draggable
          onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'intent')}
        >
          Intención
        </div>

        <div
          className="nodo nodo-action left-panel-bloque"
          draggable
          onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'action')}
        >
          Acción
        </div>

        <div
          className="nodo nodo-bot left-panel-bloque"
          draggable
          onDragStart={(evento) => evento.dataTransfer.setData('application/tipoNodo', 'bot')}
        >
          Subchatbot
        </div>
      </div>

      <div className="left-panel-titulo">Herramientas</div>

      <div className="left-panel-lista">
        {elementosHerramientas}
        {herramientas.length === 0 && <div className="left-panel-empty">Todavía no hay herramientas</div>}
      </div>

      <select
        className="left-panel-crear-tipo"
        value={tipoNew}
        onChange={(evento) => setTipoNew(evento.target.value)}
      >
        {opcionesTipos}
      </select>
      <button className="left-panel-crear-boton" onClick={() => newHerramienta(tipoNew)}>Añadir herramienta</button>

      <div className="left-panel-titulo">Bases de conocimiento</div>

      <div className="left-panel-lista">
        {elementosBases}
        {bases.length === 0 && <div className="left-panel-empty">Todavía no hay bases de conocimiento</div>}
      </div>

      <button className="left-panel-crear-boton" onClick={() => newBase()}>Añadir base de conocimiento</button>
    </div>
  );
}
