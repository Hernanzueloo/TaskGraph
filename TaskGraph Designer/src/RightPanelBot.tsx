// Panel derecho con la configuración general del bot (BotConfig.ts)

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import { entryNode } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import type { CustomNode } from './Nodes.tsx';
import type { Tool } from './Tools.ts';
import './RightPanel.css';

// La configuración se guarda en App.tsx porque el panel se borra al seleccionar otra cosa

type RightPanelBotProps = {
  config: BotConfig;
  setConfig: (config: BotConfig) => void;
  nodos: CustomNode[];
  herramientas: Tool[];
  setHerramientas: (herramientas: Tool[]) => void;
};

export function RightPanelBot({ config, setConfig, nodos, herramientas, setHerramientas }: RightPanelBotProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  function cambiarConfig(cambios: Partial<BotConfig>) {
    const configNew = { ...config, ...cambios };
    setConfig(configNew);
  }

  function cambiarCampo(posicion: number, valor: string) {
    const campos = [...config.stateFields];
    campos[posicion] = valor;
    cambiarConfig({ stateFields: campos });
  }

  /**
   * Borra un campo del estado y lo quita de los nodos y herramientas que lo usan.
   */
  function borrarCampo(posicion: number) {
    const campoBorrado = config.stateFields[posicion];

    const campos = [...config.stateFields];
    campos.splice(posicion, 1);
    cambiarConfig({ stateFields: campos });

    if (!campoBorrado || campos.includes(campoBorrado)) {
      return;
    }

    for (const nodo of nodos) {
      if (nodo.type === 'chatbot') {
        const requiredFields = nodo.data.requiredFields.filter((campo) => campo !== campoBorrado);
        const sets = nodo.data.sets.filter((fieldSet) => fieldSet.field !== campoBorrado);
        updateNodeData(nodo.id, { requiredFields: requiredFields, sets: sets });
      }

      if (nodo.type === 'action') {
        const resets = nodo.data.resets.filter((fieldReset) => fieldReset.field !== campoBorrado);
        updateNodeData(nodo.id, { resets: resets });
      }
    }

    const herramientasNew: Tool[] = [];
    for (const herramienta of herramientas) {
      if ('field' in herramienta && herramienta.field === campoBorrado) {
        herramientasNew.push({ ...herramienta, field: '' });
      } else {
        herramientasNew.push(herramienta);
      }
    }
    setHerramientas(herramientasNew);
  }

  function newCampo() {
    const campos = [...config.stateFields, ''];
    cambiarConfig({ stateFields: campos });
  }

  const idEntrada = entryNode(config, nodos);

  const opcionesEntrada: ReactElement[] = [];
  for (const nodo of nodos) {
    opcionesEntrada.push(
      <option key={nodo.id} value={nodo.id}>{nodo.data.name}</option>
    );
  }

  const filasCampos: ReactElement[] = [];
  for (const [posicion, campo] of config.stateFields.entries()) {
    filasCampos.push(
      <div key={posicion} className="right-panel-fila">
        <input
          value={campo}
          onChange={(evento) => cambiarCampo(posicion, evento.target.value)}
        />
        <button onClick={() => borrarCampo(posicion)}>✕</button>
      </div>
    );
  }

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Configuración del bot</div>

      <label className="right-panel-campo">
        Nombre del bot
        <input
          value={config.name}
          onChange={(evento) => cambiarConfig({ name: evento.target.value })}
        />
      </label>

      <label className="right-panel-campo">
        Mensaje inicial
        <textarea
          className="right-panel-bienvenida"
          value={config.welcomeMessage}
          onChange={(evento) => cambiarConfig({ welcomeMessage: evento.target.value })}
        />
      </label>

      {/* TaskBotBuilder(model, provider, temperature) */}
      <div className="right-panel-seccion">LLM</div>

      <label className="right-panel-campo">
        Proveedor
        <select
          value={config.provider}
          onChange={(evento) => cambiarConfig({ provider: evento.target.value })}
        >
          <option value="groq">Groq</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
        </select>
      </label>

      <label className="right-panel-campo">
        Modelo
        <input
          value={config.model}
          onChange={(evento) => cambiarConfig({ model: evento.target.value })}
        />
      </label>

      <label className="right-panel-check">
        <input
          type="checkbox"
          checked={config.apiKeyEnv}
          onChange={(evento) => cambiarConfig({ apiKeyEnv: evento.target.checked })}
        />
        La API Key está en la variable de entorno {config.provider.toUpperCase()}_API_KEY
      </label>

      {!config.apiKeyEnv && (
        <label className="right-panel-campo">
          API Key
          <input
            type="password"
            value={config.apiKey}
            onChange={(evento) => cambiarConfig({ apiKey: evento.target.value })}
          />
        </label>
      )}

      <label className="right-panel-campo">
        Temperatura
        <input
          type="number"
          min={0}
          step={0.1}
          value={config.temperature}
          onChange={(evento) => cambiarConfig({ temperature: Number(evento.target.value) })}
        />
      </label>

      <div className="right-panel-seccion">Nodo de entrada</div>

      <label className="right-panel-campo">
        <select
          value={idEntrada}
          onChange={(evento) => cambiarConfig({ entryNode: evento.target.value })}
        >
          {opcionesEntrada}
        </select>
      </label>

      <div className="right-panel-seccion">Memoria</div>

      <label className="right-panel-check">
        <input
          type="checkbox"
          checked={config.summarizeEnabled}
          onChange={(evento) => cambiarConfig({ summarizeEnabled: evento.target.checked })}
        />
        Resumir los mensajes antiguos
      </label>

      {config.summarizeEnabled && (
        <>
          <label className="right-panel-campo">
            Número de mensajes a partir del cual se resume
            <input
              type="number"
              min={1}
              value={config.threshold}
              onChange={(evento) => cambiarConfig({ threshold: Number(evento.target.value) })}
            />
          </label>

          <label className="right-panel-campo">
            Número de mensajes que se mantienen tras resumir
            <input
              type="number"
              min={0}
              value={config.keep}
              onChange={(evento) => cambiarConfig({ keep: Number(evento.target.value) })}
            />
          </label>
        </>
      )}

      <label className="right-panel-check">
        <input
          type="checkbox"
          checked={config.sqliteMemory}
          onChange={(evento) => cambiarConfig({ sqliteMemory: evento.target.checked })}
        />
        Guardar la memoria en SQLite
      </label>

      {config.sqliteMemory && (
        <label className="right-panel-campo">
          Archivo de la base de datos
          <input
            value={config.dbPath}
            onChange={(evento) => cambiarConfig({ dbPath: evento.target.value })}
          />
        </label>
      )}

      <div className="right-panel-seccion">Campos del estado</div>

      {filasCampos}

      <button className="right-panel-boton" onClick={newCampo}>Añadir campo</button>    </div>
  );
}
