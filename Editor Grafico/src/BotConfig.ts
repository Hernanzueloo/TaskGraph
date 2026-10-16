/**
 * En este archivo se define la configuración general del bot:
 */

import type { CustomNode } from './nodos.tsx';

// ------------------------------------------------------
// Definición del tipo de datos de la configuración
// ------------------------------------------------------

export type BotConfig = {
  // TaskBotBuilder(model, provider, temperature)
  model: string;            // Nombre del modelo del LLM
  provider: string;         // Proveedor del LLM (soportados groq, openai y anthropic)
  temperature: number;      // Creatividad del LLM

  // entryNode
  entryNode: string;        // id del nodo de entrada

  // with_summarization(threshold, keep)
  summarization: boolean;   // True si y sólo si están activados los resúmenes
  threshold: number;        // Número de mensajes a partir del cual se empieza a resumir
  keep: number;             // Número de mensajes que se mantienen en memoria tras resumir

  // with_sqlite_memory(db_path)
  sqliteMemory: boolean;    // True si y sólo si se activa la persistencia en disco
  dbPath: string;           // PATH al archivo donde se guardará la memoria

  // with_state(*fields)
  stateFields: string[];    // Nombres de los campos extra del estado
  // TODO meter y definir herramientas
};

// ------------------------------------------------------
// Configuración por defecto
// ------------------------------------------------------

// Se usan los mismos valores por defecto que en la librería
export const configInicial: BotConfig = {
  model: 'gpt-4o-mini',
  provider: 'openai',
  temperature: 0,

  entryNode: '',

  summarization: false,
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
export function nodoDeEntrada(config: BotConfig, nodos: CustomNode[]): string {
  // Nodo de entrada elegido por el usuario
  const entradaUser = nodos.some((nodo) => nodo.id === config.entryNode);
  if (entradaUser) {
    return config.entryNode;
  }

  // Primer nodo añadido
  if (nodos.length > 0) {
    return nodos[0].id;
  }

  // Si no hay nodoss
  return '';
}
