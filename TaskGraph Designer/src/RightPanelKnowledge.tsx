// Panel derecho para editar la base de conocimiento (RAG) seleccionada

import type { ReactElement } from 'react';
import { EMBEDDINGS_PROVIDERS } from './Knowledge.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './RightPanel.css';

type RightPanelKnowledgeProps = {
  base: KnowledgeBase;
  guardar: (base: KnowledgeBase) => void;
  borrar: () => void;
};

export function RightPanelKnowledge({ base, guardar, borrar }: RightPanelKnowledgeProps) {
  // Se sacan el modelo por defecto y el texto de la API Key del proveedor elegido
  const opcionesProveedores: ReactElement[] = [];
  let defaultModel = '';
  let apiKey = '';
  for (const proveedor of EMBEDDINGS_PROVIDERS) {
    opcionesProveedores.push(
      <option key={proveedor.provider} value={proveedor.provider}>{proveedor.texto}</option>
    );
    if (proveedor.provider === base.provider) {
      defaultModel = proveedor.model;
      apiKey = proveedor.apiKey;
    }
  }

  let textoApiKey = 'Los embeddings se calculan en local y no necesitan API Key.';
  if (apiKey) {
    textoApiKey = `La API Key se lee de la variable de entorno ${apiKey}.`;
  }

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Base de conocimiento</div>
      <div className="right-panel-empty">RAG (KnowledgeBase)</div>

      <label className="right-panel-campo">
        Nombre
        <input
          value={base.name}
          onChange={(evento) => guardar({ ...base, name: evento.target.value.replaceAll(' ', '_') })}
        />
      </label>

      <div className="right-panel-seccion">Documentos</div>

      <label className="right-panel-campo">
        Origen de los documentos
        <select
          value={base.source}
          onChange={(evento) => guardar({ ...base, source: evento.target.value as KnowledgeBase['source'] })}
        >
          <option value="path">Leerlos de un archivo de texto</option>
          <option value="list">Escribirlos aquí</option>
        </select>
      </label>

      {/* documents como Path (si y sólo si se leen de un archivo) */}
      {base.source === 'path' && (
        <label className="right-panel-campo">
          Archivo de texto con los documentos (separados por una línea en blanco)
          <input
            value={base.path}
            placeholder="documentos.txt"
            onChange={(evento) => guardar({ ...base, path: evento.target.value })}
          />
        </label>
      )}

      {/* documents como List[str] (si y sólo si no se leen de un archivo) */}
      {base.source === 'list' && (
        <label className="right-panel-campo">
          Documentos (separados por una línea en blanco)
          <textarea
            value={base.documents}
            onChange={(evento) => guardar({ ...base, documents: evento.target.value })}
          />
        </label>
      )}

      <div className="right-panel-seccion">Modelo de embeddings</div>

      <label className="right-panel-campo">
        Proveedor
        <select
          value={base.provider}
          onChange={(evento) => guardar({ ...base, provider: evento.target.value })}
        >
          {opcionesProveedores}
        </select>
      </label>
      <div className="right-panel-ayuda">{textoApiKey}</div>

      {apiKey && (
        <label className="right-panel-check">
          <input
            type="checkbox"
            checked={base.apiKeyEnv}
            onChange={(evento) => guardar({ ...base, apiKeyEnv: evento.target.checked })}
          />
          Está en las variables de entorno
        </label>
      )}

      {apiKey && !base.apiKeyEnv && (
        <label className="right-panel-campo">
          API Key
          <input
            type="password"
            value={base.apiKey}
            onChange={(evento) => guardar({ ...base, apiKey: evento.target.value })}
          />
        </label>
      )}

      <label className="right-panel-campo">
        Modelo
        <input
          value={base.model}
          placeholder={defaultModel}
          onChange={(evento) => guardar({ ...base, model: evento.target.value })}
        />
      </label>

      <button className="right-panel-boton right-panel-boton-borrar" onClick={borrar}>Borrar base de conocimiento</button>
    </div>
  );
}
