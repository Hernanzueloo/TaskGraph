import type { CustomNode } from './Nodes.tsx';

export type BotConfig = {
  name: string;
  welcomeMessage: string;   // sólo se usa en el modo consola

  // TaskBotBuilder(model, provider, temperature)
  model: string;
  provider: string;         // groq, openai o anthropic
  temperature: number;
  apiKey: string;
  apiKeyEnv: boolean;       // true si la API Key está en las variables de entorno

  entryNode: string;        // si está vacío se usa el primer nodo

  // with_summarization(threshold, keep)
  summarizeEnabled: boolean;
  threshold: number;
  keep: number;

  // with_sqlite_memory(db_path)
  sqliteMemory: boolean;
  dbPath: string;

  stateFields: string[];    // with_state(*fields)
};

// Mismos valores por defecto que en la librería
export const configInic: BotConfig = {
  name: 'chatbot',
  welcomeMessage: 'Chatbot conectado.',

  model: 'gpt-4o-mini',
  provider: 'openai',
  temperature: 0,
  apiKey: '',
  apiKeyEnv: false,

  entryNode: '',

  summarizeEnabled: false,
  threshold: 6,
  keep: 4,

  sqliteMemory: false,
  dbPath: 'chat_memory.sqlite',

  stateFields: [],
};

/**
 * Devuelve el id del nodo de entrada. Si no hay se coge el primer nodo, igual que en la librería.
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

// Quita los campos vacíos y los repetidos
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
