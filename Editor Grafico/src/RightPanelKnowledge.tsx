/**
 * En este archivo se define el panel de la derecha que permite editar la base de conocimiento (RAG) seleccionada.
 */

import type { ReactElement } from 'react';
import { EMBEDDINGS_PROVIDERS } from './Knowledge.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import './RightPanel.css';

// Properties que recibe el panel
type RightPanelKnowledgeProps = {
  base: KnowledgeBase;                        // Base de conocimiento seleccionada
  guardar: (base: KnowledgeBase) => void;     // Función para guardar la base de conocimiento modificada
  borrar: () => void;                         // Función para borrar la base de conocimiento
};

/**
 * Panel con los parámetros de la base de conocimiento seleccionada.
 *
 * Args:
 *     base: base de conocimiento seleccionada.
 *     guardar: función para guardar la base de conocimiento modificada.
 *     borrar: función para borrar la base de conocimiento.
 */
export function RightPanelKnowledge({ base, guardar, borrar }: RightPanelKnowledgeProps) {
  // Se crea una opción por cada proveedor de embeddings y se buscan el modelo por defecto y la API Key del proveedor elegido
  const opcionesProveedores: ReactElement[] = [];
  let modeloPorDefecto = '';
  let apiKey = '';
  for (const proveedor of EMBEDDINGS_PROVIDERS) {
    opcionesProveedores.push(
      <option key={proveedor.provider} value={proveedor.provider}>{proveedor.texto}</option>
    );
    if (proveedor.provider === base.provider) {
      modeloPorDefecto = proveedor.modelo;
      apiKey = proveedor.apiKey;
    }
  }

  // Información sobre la API Key
  let textoApiKey = 'Los embeddings se calculan en local y no necesitan API Key.';
  if (apiKey) {
    textoApiKey = `La API Key se lee de la variable de entorno ${apiKey}.`;
  }

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Base de conocimiento</div>
      <div className="right-panel-vacio">RAG (KnowledgeBase)</div>

      {/* name */}
      <label className="right-panel-campo">
        Nombre
        <input
          value={base.name}
          onChange={(evento) => guardar({ ...base, name: evento.target.value })}
        />
      </label>

      {/* documents */}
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

      {/* embeddings: provider y model */}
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

      <label className="right-panel-campo">
        Modelo
        <input
          value={base.model}
          placeholder={modeloPorDefecto}
          onChange={(evento) => guardar({ ...base, model: evento.target.value })}
        />
      </label>

      <button className="right-panel-boton right-panel-boton-borrar" onClick={borrar}>Borrar base de conocimiento</button>
    </div>
  );
}
