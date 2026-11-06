/**
 * En este archivo se define la configuración general del bot:
 */

import type { CustomNode } from './Nodes.tsx';

// ------------------------------------------------------
// Definición del tipo de datos de la configuración
// ------------------------------------------------------

export type BotConfig = {
  name: string;             // Nombre del bot
  welcomeMessage: string;   // Mensaje de introducción en el modo consola

  // TaskBotBuilder(model, provider, temperature)
  model: string;            // Nombre del modelo del LLM
  provider: string;         // Nombre del proveedor (soportados groq, openai, anthropic)
  temperature: number;      // Creatividad del LLM

  // entryNode
  entryNode: string;        // id del nodo al que se redirigen los mensajes del usuario

  // with_summarization(threshold, keep)
  summarizeEnabled: boolean; // True si y sólo si los resúmenes están activados
  threshold: number;        // Número de mensajes a partir del cual se empieza a resumir
  keep: number;             // Número de mensajes que se mantienen en memoria tras resumir (si es mayor o igual que threshold no se resumirá)

  // with_sqlite_memory(db_path)
  sqliteMemory: boolean;    // True si y sólo si se activa la persistencia en disco
  dbPath: string;           // PATH al archivo donde se guardará la memoria

  // with_state(*fields)
  stateFields: string[];    // Campos extra para añadir a la memoria (aparte de messages y summary)
};

// ------------------------------------------------------
// Configuración por defecto
// ------------------------------------------------------

// Se usan los mismos valores por defecto que en la librería
export const configInic: BotConfig = {
  name: 'chatbot',
  welcomeMessage: 'Chatbot conectado.\n',

  model: 'gpt-4o-mini',
  provider: 'openai',
  temperature: 0,

  entryNode: '',

  summarizeEnabled: false,
  threshold: 6,
  keep: 4,

  sqliteMemory: false,
  dbPath: 'chat_memory.sqlite',

  stateFields: [],
};

// ------------------------------------------------------
// Nodo de entrada
// ------------------------------------------------------

/**
 * Devuelve el id del nodo de entrada del bot.
 *
 * Args:
 *     config: configuración del bot.
 *     nodos: nodos del lienzo.
 *
 * Returns:
 *     string: id del nodo de entrada.
 */
export function entryNode(config: BotConfig, nodos: CustomNode[]): string {
  const entryUser = nodos.some((nodo) => nodo.id === config.entryNode);
  if (entryUser) {
    return config.entryNode;
  }

  if (nodos.length > 0) {
    return nodos[0].id;
  }

  return '';
}

// ------------------------------------------------------
// Campos del estado
// ------------------------------------------------------

/**
 * Devuelve los campos del estado que se pueden elegir.
 *
 * Args:
 *     camposEstado: campos extra del estado.
 *
 * Returns:
 *     string[]: campos que se pueden elegir.
 */
export function camposValid(camposEstado: string[]): string[] {
  const campos: string[] = [];
  for (const campo of camposEstado) {
    if (!campo || campos.includes(campo)) {
      continue;
    }
    campos.push(campo);
  }
  return campos;
}
