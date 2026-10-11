import type { DragEvent } from 'react';
import './ObjectsBar.css';

// Cuando se empieza a arrastrar un bloque se guarda su tipo
function alArrastrar(evento: DragEvent<HTMLDivElement>, tipo: string) {
  evento.dataTransfer.setData('application/reactflow', tipo);
  evento.dataTransfer.effectAllowed = 'move';
}

export default function BarraLateral() {
  return (
    <aside className="barra-lateral">
      <div className="barra-lateral-titulo">Nodos</div>
      <div
        className="nodo nodo-chatbot barra-lateral-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'chatbot')}
      >
        Chatbot
      </div>
      <div
        className="nodo nodo-intent barra-lateral-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'intent')}
      >
        Intención
      </div>
      <div
        className="nodo nodo-action barra-lateral-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'action')}
      >
        Acción
      </div>
      <div
        className="nodo nodo-bot barra-lateral-bloque"
        draggable
        onDragStart={(evento) => alArrastrar(evento, 'bot')}
      >
        Subchatbot
      </div>
    </aside>
  );
}
