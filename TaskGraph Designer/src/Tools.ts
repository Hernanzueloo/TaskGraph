// Herramientas que se pueden crear en el editor. Cada tipo corresponde a una función tool_* de la librería.

// tool_save: almacena datos en el estado
export type ToolSave = {
  id: string;
  type: 'save';
  name: string;
  description: string;    // la lee el LLM para saber cuándo usarla
  field: string;
  tipo: string;
  options: string[];      // vacía = cualquier valor
  validator: string;      // código Python de la función
};

// tool_set: guarda un valor fijo en un campo del estado
export type ToolSet = {
  id: string;
  type: 'set';
  name: string;
  description: string;
  field: string;
  value: string;
};

// tool_sql: ejecuta un comando SQL en una base de datos SQLite
export type ToolSql = {
  id: string;
  type: 'sql';
  name: string;
  description: string;
  database: string;
  query: string;          // con un "?" por cada variable
  variables: string[];    // en el mismo orden que los "?"
  rows: number;           // sólo cuenta en los SELECT
};

// tool_search: busca información en internet con Tavily
export type ToolSearch = {
  id: string;
  type: 'search';
  name: string;
  description: string;
  maxResults: number;
  includeDomains: string[];
};

// tool_custom: crea una tool a partir de una función
export type ToolCustom = {
  id: string;
  type: 'custom';
  name: string;
  description: string;
  func: string;
  field: string;          // si está vacío el retorno no se guarda en el estado
};

export type Tool = ToolSave | ToolSet | ToolSql | ToolSearch | ToolCustom;

export const TOOL_TYPES = [
  { tipo: 'save', texto: 'Guardar un valor (tool_save)' },
  { tipo: 'set', texto: 'Fijar un valor (tool_set)' },
  { tipo: 'sql', texto: 'Consulta SQL (tool_sql)' },
  { tipo: 'search', texto: 'Búsqueda web (tool_search)' },
  { tipo: 'custom', texto: 'Personalizada (tool_custom)' },
];

/**
 * Crea una herramienta nueva con los valores por defecto de su tipo.
 * @throws {Error} si el tipo no es save, set, sql, search o custom.
 */
export function crearHerramienta(tipo: string, id: string): Tool {
  if (tipo === 'save') {
    return { id: id, type: 'save', name: id, description: '', field: '', tipo: 'str', options: [], validator: '' };
  }
  if (tipo === 'set') {
    return { id: id, type: 'set', name: id, description: '', field: '', value: 'True' };
  }
  if (tipo === 'sql') {
    return { id: id, type: 'sql', name: id, description: '', database: '', query: '', variables: [], rows: 5 };
  }
  if (tipo === 'search') {
    return { id: id, type: 'search', name: id, description: '', maxResults: 3, includeDomains: [] };
  }
  if (tipo === 'custom') {
    return { id: id, type: 'custom', name: id, description: '', func: 'def herramienta(argumento: str) -> str:\n    return ""', field: '' };
  }

  throw new Error(`${tipo} no es un tipo de herramienta soportado`);
}
