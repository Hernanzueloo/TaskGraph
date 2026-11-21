// Panel derecho para editar el nodo seleccionado. Los cambios se guardan en el nodo con updateNodeData.

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import { camposValid } from './BotConfig.ts';
import type { ActionNode, ChatbotNode, CustomNode, FieldValue, Intent, IntentNode } from './Nodes.tsx';
import type { Tool } from './Tools.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './RightPanel.css';

type RightPanelNodeProps = {
  nodo: CustomNode;
  nodos: CustomNode[];
  camposEstado: string[];
  herramientas: Tool[];
  bases: KnowledgeBase[];
};

export function RightPanelNode({ nodo, nodos, camposEstado, herramientas, bases }: RightPanelNodeProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Propiedades</div>

      <label className="right-panel-campo">
        Nombre
        <input
          value={nodo.data.name}
          onChange={(evento) => updateNodeData(nodo.id, { name: evento.target.value })}
        />
      </label>

      {(nodo.type === 'chatbot' || nodo.type === 'intent')
      && (<label className="right-panel-campo">
          Prompt
          <textarea
            value={nodo.data.prompt}
            onChange={(evento) => updateNodeData(nodo.id, { prompt: evento.target.value })}
          />
        </label>
      )}

      {nodo.type === 'chatbot' && (
        <SectionChatbot
          nodo={nodo}
          nodos={nodos}
          camposEstado={camposEstado}
          herramientas={herramientas}
          bases={bases}
        />
      )}

      {nodo.type === 'intent' && <SectionIntents nodo={nodo} nodos={nodos} />}

      {nodo.type === 'action' && <SectionAccion nodo={nodo} nodos={nodos} camposEstado={camposEstado} />}

      {nodo.type === 'bot' && (
        <>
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
  nodo: ChatbotNode;
  nodos: CustomNode[];
  camposEstado: string[];
  herramientas: Tool[];
  bases: KnowledgeBase[];
};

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

  const opcionesBases: ReactElement[] = [];
  for (const base of bases) {
    opcionesBases.push(
      <option key={base.id} value={base.id}>{base.name}</option>
    );
  }

  return (
    <>
      <div className="right-panel-seccion">Herramientas</div>

      {bloqueHerramientas}
      {herramientas.length === 0 && <div className="right-panel-empty">No hay herramientas creadas</div>}

      {/* parallel_tool_calls sólo si hay alguna tool */}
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
  nodo: IntentNode;
  nodos: CustomNode[];
};

function SectionIntents({ nodo, nodos }: SectionIntentsProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  function cambiarIntent(posicion: number, cambios: Partial<Intent>) {
    const intents = [...nodo.data.intents];
    intents[posicion] = { ...intents[posicion], ...cambios };
    updateNodeData(nodo.id, { intents: intents });
  }

  function borrarIntent(posicion: number) {
    const intents = [...nodo.data.intents];
    intents.splice(posicion, 1);
    updateNodeData(nodo.id, { intents: intents });
  }

  function newIntent() {
    const intentNew: Intent = { name: '', target: '', sticky: false };
    const intents = [...nodo.data.intents, intentNew];
    updateNodeData(nodo.id, { intents: intents });
  }

  // Un intent node no puede mandarse el mensaje a sí mismo
  const opcionesDestino: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.id === nodo.id) {
      continue;
    }
    opcionesDestino.push(
      <option key={otroNodo.id} value={otroNodo.id}>{otroNodo.data.name}</option>
    );
  }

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
      <div className="right-panel-seccion">Intenciones</div>

      {bloqueIntents}

      <button className="right-panel-boton" onClick={newIntent}>Añadir intención</button>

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
  nodo: ActionNode;
  nodos: CustomNode[];
  camposEstado: string[];
};

function SectionAccion({ nodo, nodos, camposEstado }: SectionAccionProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  return (
    <>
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

// Añade el elemento si se marca y lo quita si se desmarca
function cambiarSeleccion(lista: string[], elemento: string, marcar: boolean): string[] {
  if (marcar) {
    return [...lista, elemento];
  }
  return lista.filter((otroElemento) => otroElemento !== elemento);
}

type ListaCampoValorProps = {
  lista: FieldValue[];
  camposEstado: string[];
  guardar: (lista: FieldValue[]) => void;
};

// Filas campo = valor para sets y resets
function ListaCampoValor({ lista, camposEstado, guardar }: ListaCampoValorProps) {
  function cambiarAsignacion(posicion: number, cambios: Partial<FieldValue>) {
    const listaNew = [...lista];
    listaNew[posicion] = { ...listaNew[posicion], ...cambios };
    guardar(listaNew);
  }

  function borrarAsignacion(posicion: number) {
    const listaNew = [...lista];
    listaNew.splice(posicion, 1);
    guardar(listaNew);
  }

  // None por defecto en los resets
  function newAsignacion() {
    const asignacionNew: FieldValue = { field: '', value: 'None' };
    const listaNew = [...lista, asignacionNew];
    guardar(listaNew);
  }

  const opcionesCampos: ReactElement[] = [];
  for (const campo of camposValid(camposEstado)) {
    opcionesCampos.push(
      <option key={campo} value={campo}>{campo}</option>
    );
  }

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
  selecs: string[];
  camposEstado: string[];
  guardar: (selecs: string[]) => void;
};

function BloqueCamposEstado({ selecs, camposEstado, guardar }: BloqueCamposEstadoProps) {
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
  selecs: string[];   // ids de intent nodes
  nodos: CustomNode[];
  guardar: (selecs: string[]) => void;
};

function BloqueClearIntent({ selecs, nodos, guardar }: BloqueClearIntentProps) {
  const bloque: ReactElement[] = [];
  for (const otroNodo of nodos) {
    if (otroNodo.type !== 'intent') {
      continue;   // Sólo los intent nodes tienen sticky intentions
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
