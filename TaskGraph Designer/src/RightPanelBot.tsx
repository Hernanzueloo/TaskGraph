/**
 * En este archivo se define el panel de la derecha que permite editar la configuración general del bot (BotConfig.ts).
 */

import { useReactFlow } from '@xyflow/react';
import type { ReactElement } from 'react';
import { entryNode } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import type { CustomNode } from './Nodes.tsx';
import type { Tool } from './Tools.ts';
import './RightPanel.css';

// La configuración se guarda en App.tsx en lugar de en el panel para que no se pierda cuando el panel se elimine al seleccionar otra cosa

type RightPanelBotProps = {
  config: BotConfig;                          // Configuración actual del bot
  setConfig: (config: BotConfig) => void;     // Función para guardar una configuración nueva
  nodos: CustomNode[];                        // Nodos del lienzo
  herramientas: Tool[];                       // Herramientas del proyecto
  setHerramientas: (herramientas: Tool[]) => void;  // Función para guardar la lista de herramientas
};

/**
 * Panel con la configuración general del bot.
 *
 * Args:
 *     config: configuración actual del bot.
 *     setConfig: función para guardar una configuración nueva.
 *     nodos: nodos del lienzo.
 *     herramientas: herramientas del proyecto.
 *     setHerramientas: función para guardar la lista de herramientas.
 */
export function RightPanelBot({ config, setConfig, nodos, herramientas, setHerramientas }: RightPanelBotProps) {
  const reactflow = useReactFlow<CustomNode>();
  const updateNodeData = reactflow.updateNodeData;

  /**
   * Guarda una configuración nueva en la que sólo cambian los campos indicados.
   * No se modifica config directamente porque React sólo redibuja la pantalla si recibe un objeto nuevo.
   *
   * Args:
   *     cambios: campos que cambian con su nuevo valor.
   */
  function cambiarConfig(cambios: Partial<BotConfig>) {
    const configNew = { ...config, ...cambios };
    setConfig(configNew);
  }

  /**
   * Cambia el nombre de un campo del estado.
   *
   * Args:
   *     posicion: posición del campo en la lista.
   *     valor: nuevo nombre del campo.
   */
  function cambiarCampo(posicion: number, valor: string) {
    const campos = [...config.stateFields];
    campos[posicion] = valor;
    cambiarConfig({ stateFields: campos });
  }

  /**
   * Borra un campo del estado y lo quita de todos los sitios en los que se usa.
   *
   * Args:
   *     posicion: posición del campo en la lista.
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
      // Se quita el campo borrado de los required_fields y de los sets de los chatbots
      if (nodo.type === 'chatbot') {
        const requiredFields = nodo.data.requiredFields.filter((campo) => campo !== campoBorrado);
        const sets = nodo.data.sets.filter((fieldSet) => fieldSet.field !== campoBorrado);
        updateNodeData(nodo.id, { requiredFields: requiredFields, sets: sets });
      }

      // Se quita el campo borrado de los resets de los nodos de acción
      if (nodo.type === 'action') {
        const resets = nodo.data.resets.filter((fieldReset) => fieldReset.field !== campoBorrado);
        updateNodeData(nodo.id, { resets: resets });
      }
    }

    // Se quita el campo borrado de las herramientas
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

  /**
   * Añade un campo vacío al final de la lista de campos del estado.
   */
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

  // Se crea una fila por cada campo del estado (cuadro de texto y botón de borrar)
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

      {/* name */}
      <label className="right-panel-campo">
        Nombre del bot
        <input
          value={config.name}
          onChange={(evento) => cambiarConfig({ name: evento.target.value })}
        />
      </label>

      {/* welcome_message */}
      <label className="right-panel-campo">
        Mensaje inicial
        <textarea
          className="right-panel-bienvenida"
          value={config.welcomeMessage}
          onChange={(evento) => cambiarConfig({ welcomeMessage: evento.target.value })}
        />
      </label>

      {/* LLM: TaskBotBuilder(model, provider, temperature)       */}
      <div className="right-panel-seccion">LLM</div>

      {/* provider (lista de opciones) */}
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

      {/* model */}
      <label className="right-panel-campo">
        Modelo
        <input
          value={config.model}
          onChange={(evento) => cambiarConfig({ model: evento.target.value })}
        />
      </label>

      {/* temperature */}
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

      {/* Nodo de entrada */}
      <div className="right-panel-seccion">Nodo de entrada</div>

      <label className="right-panel-campo">
        <select
          value={idEntrada}
          onChange={(evento) => cambiarConfig({ entryNode: evento.target.value })}
        >
          {opcionesEntrada}
        </select>
      </label>

      {/* Memoria: resumen y persistencia */}
      <div className="right-panel-seccion">Memoria</div>

      {/* Activar los resúmenes */}
      <label className="right-panel-check">
        <input
          type="checkbox"
          checked={config.summarizeEnabled}
          onChange={(evento) => cambiarConfig({ summarizeEnabled: evento.target.checked })}
        />
        Resumir los mensajes antiguos
      </label>

      {/* threshold y keep (sólo se muestran si los resúmenes están activados) */}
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

      {/* Activar la persistencia */}
      <label className="right-panel-check">
        <input
          type="checkbox"
          checked={config.sqliteMemory}
          onChange={(evento) => cambiarConfig({ sqliteMemory: evento.target.checked })}
        />
        Guardar la memoria en SQLite
      </label>

      {/* db_path (sólo se muestra si la persistencia está activada) */}
      {config.sqliteMemory && (
        <label className="right-panel-campo">
          Archivo de la base de datos
          <input
            value={config.dbPath}
            onChange={(evento) => cambiarConfig({ dbPath: evento.target.value })}
          />
        </label>
      )}

      {/* Campos extra del estado */}
      <div className="right-panel-seccion">Campos del estado</div>

      {filasCampos}

      <button className="right-panel-boton" onClick={newCampo}>Añadir campo</button>    </div>
  );
}
