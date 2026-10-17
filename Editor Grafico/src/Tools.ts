/**
 * En este archivo se definen las tools.
 */

// ------------------------------------------------------
// Definición de los datos que guarda cada herramienta
// ------------------------------------------------------

// tool_save: almacena datos en el estado
export type ToolSave = {
  id: string;
  type: 'save';
  name: string;           // nombre de la herramienta.
  description: string;    // descripción de la herramienta para que el LLM sepa usarla.
  field: string;          // nombre del campo en el que se guarda el valor.
  tipo: string;           // tipo del valor a guardar.
  options: string[];      // opciones admitidas para el valor (por si sólo se quieren opciones limitadas).
  validator: string;      // función encargada de validar el valor.
};

// tool_set: guarda un valor fijo en un campo del estado
export type ToolSet = {
  id: string;
  type: 'set';
  name: string;           // nombre de la herramienta.
  description: string;    // descripción de la herramienta para que el LLM sepa usarla.
  field: string;          // nombre del campo en el que se guarda el valor.
  value: string;          // valor que se guarda en el campo.
};

// tool_sql: ejecuta un comando SQL en una base de datos SQLite
export type ToolSql = {
  id: string;
  type: 'sql';
  name: string;           // nombre de la herramienta.
  description: string;    // descripción de la herramienta para que el LLM sepa usarla.
  database: string;       // archivo de la base de datos SQLite sobre la que se ejecuta el comando.
  query: string;          // comando de SQL que se va a ejecutar con un "?" por cada variable.
  variables: string[];    // nombres en orden de las variables del comando que se van a sustituir por los "?".
  rows: number;           // número de filas del resultado que se devuelven como máximo (sólo si query es un SELECT).
};

// tool_search: busca información en internet con Tavily
export type ToolSearch = {
  id: string;
  type: 'search';
  name: string;             // nombre de la herramienta.
  description: string;      // descripción de la herramienta para que el LLM sepa usarla.
  maxResults: number;       // número de páginas que se devuelven como máximo.
  includeDomains: string[]; // si no se deja vacía, la búsqueda se limita a esos dominios.
};

// tool_custom: crea una tool a partir de una función
export type ToolCustom = {
  id: string;
  type: 'custom';
  name: string;           // nombre de la herramienta.
  description: string;    // descripción de la herramienta para que el LLM sepa usarla.
  func: string;           // función que ejecuta la herramienta.
  field: string;          // nombre del campo del estado en el que se guarda el retorno de la función.
};

// Tipo genérico para las herramientas
export type Tool = ToolSave | ToolSet | ToolSql | ToolSearch | ToolCustom;

// Variable con los tipos de herramientas que se pueden crear
export const TOOL_TYPES = [
  { tipo: 'save', texto: 'Guardar un valor (tool_save)' },
  { tipo: 'set', texto: 'Fijar un valor (tool_set)' },
  { tipo: 'sql', texto: 'Consulta SQL (tool_sql)' },
  { tipo: 'search', texto: 'Búsqueda web (tool_search)' },
  { tipo: 'custom', texto: 'Personalizada (tool_custom)' },
];

// ------------------------------------------------------
// Creación de herramientas nuevas
// ------------------------------------------------------

/**
 * Crea una herramienta nueva.
 *
 * Args:
 *     tipo: tipo de la herramienta (save, set, sql, search o custom).
 *     id: id de la herramienta.
 *
 * Returns:
 *     Tool: herramienta lista para añadirla a la lista.
 *
 * Raises:
 *     Error: si el tipo no es uno de los soportados.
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
