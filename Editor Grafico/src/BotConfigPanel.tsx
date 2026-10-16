/**
 * En este archivo se define el panel de la derecha que permite editar la configuración general del bot (BotConfig.ts).
 */

import type { ReactElement } from 'react';
import { nodoDeEntrada } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import type { CustomNode } from './nodos.tsx';
import './PropertiesPanel.css';

// La configuración no se guarda en App.tsx en lugar de en el panel para que no se pierda cuando el panel se elimine al seleccionar un nodo

// Definición del tipo de dato que contiene la configuración, la función para actualizarla y los nodos del lienzo
type PropertiesPanelConfiguracion = {
  config: BotConfig;                          // Configuración actual del bot
  setConfig: (config: BotConfig) => void;     // Función para guardar una configuración nueva
  nodos: CustomNode[];                        // Nodos del lienzo
};

/**
 * Panel con la configuración general del bot.
 *
 * Args:
 *     config: configuración actual del bot.
 *     setConfig: función para guardar una configuración nueva.
 *     nodos: nodos del lienzo.
 */
export function PanelConfiguracion({ config, setConfig, nodos }: PropertiesPanelConfiguracion) {
  /**
   * Guarda una configuración nueva en la que sólo cambian los campos indicados.
   * No se modifica config directamente porque React sólo redibuja la pantalla si recibe un objeto nuevo.
   *
   * Args:
   *     cambios: campos que cambian con su nuevo valor.
   */
  function cambiarConfig(cambios: Partial<BotConfig>) {
    const configNueva = { ...config, ...cambios };    // Copia de config con los campos de cambios sobrescritos
    setConfig(configNueva);
  }

  /**
   * Cambia el nombre de un campo del estado.
   *
   * Args:
   *     posicion: posición del campo en la lista.
   *     valor: nombre nuevo del campo.
   */
  function cambiarCampo(posicion: number, valor: string) {
    const campos = [...config.stateFields];
    campos[posicion] = valor;
    cambiarConfig({ stateFields: campos });
  }

  /**
   * Borra un campo del estado.
   *
   * Args:
   *     posicion: posición del campo en la lista.
   */
  function borrarCampo(posicion: number) {
    const campos = [...config.stateFields];
    campos.splice(posicion, 1);   // Se borra 1 elemento a partir de posicion
    cambiarConfig({ stateFields: campos });
  }

  /**
   * Añade un campo vacío al final de la lista de campos del estado.
   */
  function nuevoCampo() {
    const campos = [...config.stateFields, ''];
    cambiarConfig({ stateFields: campos });
  }

  // id del nodo de entrada
  const idEntrada = nodoDeEntrada(config, nodos);

  // Se crea una la lista desplegable con los nodo del lienzo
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
      <div key={posicion} className="panel-propiedades-fila">
        <input
          value={campo}
          onChange={(evento) => cambiarCampo(posicion, evento.target.value)}
        />
        <button onClick={() => borrarCampo(posicion)}>✕</button>
      </div>
    );
  }

  return (
    <aside className="panel-propiedades">
      <div className="panel-propiedades-titulo">Configuración del bot</div>
      <div className="panel-propiedades-vacio">Selecciona un nodo para editarlo</div>

      {/* LLM: TaskBotBuilder(model, provider, temperature)       */}
      <div className="panel-propiedades-seccion">LLM</div>

      {/* provider (lista de opciones) */}
      <label className="panel-propiedades-campo">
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
      <label className="panel-propiedades-campo">
        Modelo
        <input
          value={config.model}
          onChange={(evento) => cambiarConfig({ model: evento.target.value })}
        />
      </label>

      {/* temperature */}
      <label className="panel-propiedades-campo">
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
      <div className="panel-propiedades-seccion">Nodo de entrada</div>

      <label className="panel-propiedades-campo">
        <select
          value={idEntrada}
          onChange={(evento) => cambiarConfig({ entryNode: evento.target.value })}
        >
          {opcionesEntrada}
        </select>
      </label>

      {/* Memoria: resumen y persistencia */}
      <div className="panel-propiedades-seccion">Memoria</div>

      {/* Activar los resúmenes */}
      <label className="panel-propiedades-check">
        <input
          type="checkbox"
          checked={config.summarization}
          onChange={(evento) => cambiarConfig({ summarization: evento.target.checked })}
        />
        Resumir los mensajes antiguos
      </label>

      {/* threshold y keep (sólo se muestran si los resúmenes están activados) */}
      {config.summarization && (
        <>
          <label className="panel-propiedades-campo">
            Número de mensajes a partir del cual se resume
            <input
              type="number"
              min={1}
              value={config.threshold}
              onChange={(evento) => cambiarConfig({ threshold: Number(evento.target.value) })}
            />
          </label>

          <label className="panel-propiedades-campo">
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
      <label className="panel-propiedades-check">
        <input
          type="checkbox"
          checked={config.sqliteMemory}
          onChange={(evento) => cambiarConfig({ sqliteMemory: evento.target.checked })}
        />
        Guardar la memoria en SQLite
      </label>

      {/* db_path (sólo se muestra si la persistencia está activada) */}
      {config.sqliteMemory && (
        <label className="panel-propiedades-campo">
          Archivo de la base de datos
          <input
            value={config.dbPath}
            onChange={(evento) => cambiarConfig({ dbPath: evento.target.value })}
          />
        </label>
      )}

      {/* Campos extra del estado */}
      <div className="panel-propiedades-seccion">Campos del estado</div>

      {filasCampos}

      <button className="panel-propiedades-boton" onClick={nuevoCampo}>Añadir campo</button>
      {/* TODO sección para herramientas */}
      {/* TODO sección para RAGs */}
    </aside>
  );
}
