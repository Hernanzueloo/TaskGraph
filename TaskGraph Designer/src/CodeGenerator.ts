// Validación del bot del editor y generación de su código Python

import type { Edge } from '@xyflow/react';
import { camposValid, entryNode } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import { EMBEDDINGS_PROVIDERS } from './Knowledge.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import type { CustomNode } from './Nodes.tsx';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool } from './Tools.ts';

// Los mismos que FIXED_FIELDS en state.py
const CAMPOS_RESERVADOS = ['messages', 'summary'];

// Los destinos de los intent nodes salen de las intenciones y del default
function nextNodes(nodo: CustomNode, aristas: Edge[]): string[] {
  if (nodo.type === 'intent') {
    const siguientes = nodo.data.intents.map((intent) => intent.target);
    siguientes.push(nodo.data.default);
    return siguientes;
  }
  return aristas.filter((arista) => arista.source === nodo.id).map((arista) => arista.target);
}

function envApiKeyBase(base: KnowledgeBase): string {
  for (const proveedor of EMBEDDINGS_PROVIDERS) {
    if (proveedor.provider === base.provider) {
      return proveedor.apiKey;
    }
  }

  return '';
}

// Comprueba errores antes de descargar el .py. Lanza Error si encuentra algún problema
export function validarBot(config: BotConfig, nodos: CustomNode[], aristas: Edge[], tools: Tool[], bases: KnowledgeBase[]) {
  const campos = camposValid(config.stateFields);

  if (nodos.length === 0) {
    throw new Error('El bot no tiene nodos.');
  }

  // Campos del estado
  for (const campo of campos) {
    if (CAMPOS_RESERVADOS.includes(campo)) {
      throw new Error(`El campo del estado "${campo}" está reservado por la librería.`);
    }
    if (campo.startsWith('_')) {
      throw new Error(`El campo del estado "${campo}" no puede empezar por "_".`);
    }
  }

  if (!config.apiKeyEnv && !config.apiKey) {
    throw new Error('Falta la API Key del proveedor del LLM o marcar que está en las variables de entorno.');
  }

  // Memoria
  if (config.summarizeEnabled && config.keep < 0) {
    throw new Error('El número de mensajes que se mantienen al resumir no puede ser negativo.');
  }

  // Nodos
  const nombresNodos: string[] = [];
  for (const nodo of nodos) {
    const nombre = nodo.data.name;

    if (!nombre) {
      throw new Error('Hay un nodo sin nombre.');
    }
    if (nombre.startsWith('_')) {
      throw new Error(`El nombre del nodo "${nombre}" no puede empezar por "_".`);
    }
    if (nombresNodos.includes(nombre)) {
      throw new Error(`Hay dos nodos llamados "${nombre}".`);
    }
    nombresNodos.push(nombre);

    if (nodo.type === 'chatbot') {
      if (nodo.data.requiredFields.length > 0 && !aristas.some((arista) => arista.source === nodo.id)) {
        throw new Error(`El nodo "${nombre}" tiene required_fields pero no está conectado a ningún nodo.`);
      }
      for (const campo of nodo.data.requiredFields) {
        if (!campos.includes(campo)) {
          throw new Error(`El campo "${campo}" de los required_fields del nodo "${nombre}" no está definido.`);
        }
      }
      for (const fieldSet of nodo.data.sets) {
        if (!campos.includes(fieldSet.field)) {
          throw new Error(`El nodo "${nombre}" tiene en sets un campo vacío o que no está definido.`);
        }
        if (!fieldSet.value.trim()) {
          throw new Error(`El campo "${fieldSet.field}" de los sets del nodo "${nombre}" no tiene valor.`);
        }
      }
      if (nodo.data.knowledge && nodo.data.knowledgeTopK < 1) {
        throw new Error(`El nodo "${nombre}" tiene que recuperar al menos un documento de su base de conocimiento.`);
      }
    }

    if (nodo.type === 'intent') {
      if (nodo.data.intents.length === 0) {
        throw new Error(`El intent node "${nombre}" no tiene intenciones.`);
      }
      const nombresIntents: string[] = [];
      for (const intent of nodo.data.intents) {
        if (!intent.name.trim()) {
          throw new Error(`El intent node "${nombre}" tiene una intención sin nombre.`);
        }
        if (nombresIntents.includes(intent.name)) {
          throw new Error(`El intent node "${nombre}" tiene dos intenciones llamadas "${intent.name}".`);
        }
        nombresIntents.push(intent.name);
        if (!nodos.some((destino) => destino.id === intent.target)) {
          throw new Error(`La intención "${intent.name}" del intent node "${nombre}" no tiene un nodo destino válido.`);
        }
      }
      if (!nodo.data.default) {
        throw new Error(`El intent node "${nombre}" no tiene un nodo por defecto.`);
      }
    }

    if (nodo.type === 'action') {
      if (!nodo.data.action.trim()) {
        throw new Error(`El nodo de acción "${nombre}" no tiene código.`);
      }
      for (const fieldReset of nodo.data.resets) {
        if (!campos.includes(fieldReset.field)) {
          throw new Error(`El nodo "${nombre}" tiene en resets un campo vacío o que no está definido.`);
        }
        if (!fieldReset.value.trim()) {
          throw new Error(`El campo "${fieldReset.field}" de los resets del nodo "${nombre}" no tiene valor.`);
        }
      }
    }

    if (nodo.type === 'bot') {
      if (!nodo.data.bot) {
        throw new Error(`El subchatbot "${nombre}" no tiene el nombre de su proyecto.`);
      }
    }
  }

  // Todos los nodos tienen que ser alcanzables desde el nodo de entrada
  const reached = new Set<string>([entryNode(config, nodos)]);
  const toCheck = [...reached];
  while (toCheck.length > 0) {
    const id = toCheck.pop();
    const nodo = nodos.find((nodo) => nodo.id === id);
    if (!nodo) {
      continue;
    }
    for (const nextNode of nextNodes(nodo, aristas)) {
      if (!reached.has(nextNode)) {
        reached.add(nextNode);
        toCheck.push(nextNode);
      }
    }
  }
  for (const nodo of nodos) {
    if (!reached.has(nodo.id)) {
      throw new Error(`El nodo "${nodo.data.name}" no es alcanzable.`);
    }
  }

  // Nombres que se usan en el código generado
  const nombresVars: string[] = ['bot', 'os', 'Path', 'TaskBotBuilder', 'KnowledgeBase', 'get_embeddings_model'];
  for (const tipo of TOOL_TYPES) {
    nombresVars.push(`tool_${tipo.tipo}`);
  }

  function usarNombre(nombre: string) {
    if (nombresVars.includes(nombre)) {
      throw new Error(`"${nombre}" es un nombre repetido en el código generado.`);
    }
    nombresVars.push(nombre);
  }

  // Tools
  for (const tool of tools) {
    if (!tool.name) {
      throw new Error('Hay una herramienta sin nombre.');
    }
    usarNombre(tool.name);

    if (tool.type === 'save' && tool.validator.trim()) {
      usarNombre(`${tool.name}_validator`);
    }

    if (tool.type === 'save' || tool.type === 'set') {
      if (!campos.includes(tool.field)) {
        throw new Error(`La herramienta "${tool.name}" no tiene un campo del estado en el que guardar el valor.`);
      }
    }

    if (tool.type === 'set' && !tool.value.trim()) {
      throw new Error(`La herramienta "${tool.name}" no tiene un valor que guardar.`);
    }

    if (tool.type === 'custom') {
      if (tool.field && !campos.includes(tool.field)) {
        throw new Error(`El campo "${tool.field}" de la herramienta "${tool.name}" no está en los campos del estado.`);
      }
      const primeraLinea = tool.func.split('\n')[0];
      if (!primeraLinea.startsWith('def ') || !primeraLinea.includes('(')) {
        throw new Error(`La función de la herramienta "${tool.name}" tiene que empezar con "def" en la primera línea.`);
      }
      const nombreFuncion = primeraLinea.slice('def '.length, primeraLinea.indexOf('(')).trim();
      if (nombreFuncion !== tool.name) {
        usarNombre(nombreFuncion);
      }
    }
  }

  // Bases de conocimiento
  for (const base of bases) {
    if (!base.name) {
      throw new Error('Hay una base de conocimiento sin nombre.');
    }
    usarNombre(base.name);

    if (base.source === 'path' && !base.path.trim()) {
      throw new Error(`La base de conocimiento "${base.name}" no tiene el archivo del que leer los documentos.`);
    }
    if (base.source === 'list' && !base.documents.trim()) {
      throw new Error(`La base de conocimiento "${base.name}" está vacía.`);
    }
    if (envApiKeyBase(base) && !base.apiKeyEnv && !base.apiKey) {
      throw new Error(`Falta la API Key de embeddings de la base de conocimiento "${base.name}".`);
    }
  }

  // Funciones de los nodos de acción e imports de los subchatbots
  const proyectosSubchatbot: string[] = [];
  for (const nodo of nodos) {
    if (nodo.type === 'action') {
      usarNombre(`${nodo.data.name}_action`);
    }
    if (nodo.type === 'bot' && !proyectosSubchatbot.includes(nodo.data.bot)) {
      proyectosSubchatbot.push(nodo.data.bot);
      usarNombre(`bot_${nodo.data.bot}`);
    }
  }
}

// Genera el .py que construye el bot con TaskBotBuilder (antes llama a validarBot).
// En aristas no están las de los intent nodes
export function generarCodigo(config: BotConfig, nodos: CustomNode[], aristas: Edge[], tools: Tool[], bases: KnowledgeBase[]): string {
  validarBot(config, nodos, aristas, tools, bases);

  const codigoBot: string[] = [];

  codigoBot.push('"""');
  codigoBot.push(`Chatbot ${config.name} generado con TaskGraph Designer.`);
  codigoBot.push('Este archivo tiene que estar en la carpeta TaskGraph para poder importar la librería.');
  codigoBot.push('"""');
  codigoBot.push('');
  codigoBot.push('import os');
  codigoBot.push('from pathlib import Path');
  let importsLibreria = 'TaskBotBuilder';
  if (bases.length > 0) {
    importsLibreria += ', KnowledgeBase, get_embeddings_model';
  }
  for (const tipo of TOOL_TYPES) {
    importsLibreria += `, tool_${tipo.tipo}`;
  }
  codigoBot.push(`from src import ${importsLibreria}`);

  // Imports de los subchatbots
  const importSubchatbot: string[] = [];
  for (const nodo of nodos) {
    if (nodo.type === 'bot' && !importSubchatbot.includes(nodo.data.bot)) {
      codigoBot.push(`from ${nodo.data.bot} import bot as bot_${nodo.data.bot}`);
      importSubchatbot.push(nodo.data.bot);
    }
  }
  codigoBot.push('');

  // Tools
  for (const tool of tools) {
    // tool_save(field, description, name, type, options, validator)
    if (tool.type === 'save') {
      if (tool.validator.trim()) {
        codigoBot.push(`def ${tool.name}_validator(value):`);
        for (const linea of tool.validator.split('\n')) {
          codigoBot.push(`    ${linea}`);
        }
        codigoBot.push('');
      }

      codigoBot.push(`${tool.name} = tool_save(`);
      codigoBot.push(`    field=${JSON.stringify(tool.field)},`);
      codigoBot.push(`    description=${JSON.stringify(tool.description)},`);
      codigoBot.push(`    name=${JSON.stringify(tool.name)},`);
      codigoBot.push(`    type=${tool.tipo},`);

      let options = '';
      for (const option of tool.options) {
        if (options) {
          options += ', ';
        }
        if (tool.tipo === 'str') {
          options += JSON.stringify(option);
        } else {
          options += option;
        }
      }
      if (options) {
        codigoBot.push(`    options=[${options}],`);
      }

      if (tool.validator.trim()) {
        codigoBot.push(`    validator=${tool.name}_validator,`);
      }
      codigoBot.push(')');
    }

    // tool_set(field, description, name, value)
    if (tool.type === 'set') {
      codigoBot.push(`${tool.name} = tool_set(`);
      codigoBot.push(`    field=${JSON.stringify(tool.field)},`);
      codigoBot.push(`    description=${JSON.stringify(tool.description)},`);
      codigoBot.push(`    name=${JSON.stringify(tool.name)},`);
      codigoBot.push(`    value=${tool.value},`);
      codigoBot.push(')');
    }

    // tool_sql(database, query, variables, description, name, rows)
    if (tool.type === 'sql') {
      codigoBot.push(`${tool.name} = tool_sql(`);
      codigoBot.push(`    database=Path(${JSON.stringify(tool.database)}),`);
      codigoBot.push(`    query=${JSON.stringify(tool.query)},`);
      codigoBot.push(`    variables=${JSON.stringify(tool.variables)},`);
      codigoBot.push(`    description=${JSON.stringify(tool.description)},`);
      codigoBot.push(`    name=${JSON.stringify(tool.name)},`);
      codigoBot.push(`    rows=${tool.rows},`);
      codigoBot.push(')');
    }

    // tool_search(description, name, max_results, include_domains)
    if (tool.type === 'search') {
      codigoBot.push(`${tool.name} = tool_search(`);
      codigoBot.push(`    description=${JSON.stringify(tool.description)},`);
      codigoBot.push(`    name=${JSON.stringify(tool.name)},`);
      codigoBot.push(`    max_results=${tool.maxResults},`);
      if (tool.includeDomains.length > 0) {
        codigoBot.push(`    include_domains=${JSON.stringify(tool.includeDomains)},`);
      }
      codigoBot.push(')');
    }

    // tool_custom(func, description, name, field)
    if (tool.type === 'custom') {
      // El nombre de la función puede no coincidir con el de la tool
      const primeraLinea = tool.func.split('\n')[0];
      const inicio = 'def '.length;
      const fin = primeraLinea.indexOf('(');
      const nombreFuncion = primeraLinea.slice(inicio, fin).trim();

      codigoBot.push(tool.func);
      codigoBot.push('');
      codigoBot.push(`${tool.name} = tool_custom(`);
      codigoBot.push(`    func=${nombreFuncion},`);
      codigoBot.push(`    description=${JSON.stringify(tool.description)},`);
      codigoBot.push(`    name=${JSON.stringify(tool.name)},`);
      if (tool.field) {
        codigoBot.push(`    field=${JSON.stringify(tool.field)},`);
      }
      codigoBot.push(')');
    }

    codigoBot.push('');
  }

  // KnowledgeBase(documents, embeddings)
  for (const base of bases) {
    if (envApiKeyBase(base) && !base.apiKeyEnv) {
      codigoBot.push(`os.environ[${JSON.stringify(envApiKeyBase(base))}] = ${JSON.stringify(base.apiKey)}`);
    }
    codigoBot.push(`${base.name} = KnowledgeBase(`);

    if (base.source === 'path') {
      codigoBot.push(`    Path(${JSON.stringify(base.path)}),`);
    } else {
      codigoBot.push('    [');
      for (const documento of base.documents.split('\n\n')) {
        codigoBot.push(`        ${JSON.stringify(documento.trim())},`);
      }
      codigoBot.push('    ],');
    }

    codigoBot.push(`    get_embeddings_model(${JSON.stringify(base.provider)}, ${JSON.stringify(base.model)}),`);
    codigoBot.push(')');
    codigoBot.push('');
  }

  // Funciones de los nodos de acción
  for (const nodo of nodos) {
    if (nodo.type === 'action') {
      codigoBot.push(`def ${nodo.data.name}_action(state):`);
      for (const linea of nodo.data.action.split('\n')) {
        codigoBot.push(`    ${linea}`);
      }
      codigoBot.push('');
    }
  }

  // TaskBotBuilder(model, provider, temperature)
  codigoBot.push('bot = (');
  codigoBot.push('    TaskBotBuilder(');
  codigoBot.push(`        model=${JSON.stringify(config.model)},`);
  codigoBot.push(`        provider=${JSON.stringify(config.provider)},`);
  codigoBot.push(`        temperature=${config.temperature},`);
  if (!config.apiKeyEnv) {
    codigoBot.push(`        api_key=${JSON.stringify(config.apiKey)},`);
  }
  codigoBot.push('    )');

  // with_state(*fields)
  const campos = camposValid(config.stateFields);
  if (campos.length > 0) {
    let argumentos = '';
    for (const campo of campos) {
      if (argumentos) {
        argumentos += ', ';
      }
      argumentos += JSON.stringify(campo);
    }
    codigoBot.push(`    .with_state(${argumentos})`);
  }

  const nodoIdName: Record<string, string> = {};
  for (const nodo of nodos) {
    nodoIdName[nodo.id] = nodo.data.name;
  }

  const toolIdName: Record<string, string> = {};
  for (const tool of tools) {
    toolIdName[tool.id] = tool.name;
  }

  const baseIdName: Record<string, string> = {};
  for (const base of bases) {
    baseIdName[base.id] = base.name;
  }

  const idEntrada = entryNode(config, nodos);

  // add_node
  for (const nodo of nodos) {
    // add_chatbot_node(name, prompt, tools, required_fields, goto, sets, knowledge, knowledge_top_k, parallel_tool_calls, clear_intent, entry)
    if (nodo.type === 'chatbot') {
      codigoBot.push('    .add_chatbot_node(');
      codigoBot.push(`        name=${JSON.stringify(nodo.data.name)},`);
      codigoBot.push(`        prompt=${JSON.stringify(nodo.data.prompt)},`);

      let toolsNodo = '';
      for (const id of nodo.data.tools) {
        if (toolsNodo) {
          toolsNodo += ', ';
        }
        toolsNodo += toolIdName[id];
      }
      if (toolsNodo) {
        codigoBot.push(`        tools=[${toolsNodo}],`);
      }

      if (nodo.data.requiredFields.length > 0) {
        codigoBot.push(`        required_fields=${JSON.stringify(nodo.data.requiredFields)},`);
      }

      const arista = aristas.find((arista) => arista.source === nodo.id);
      if (arista) {
        codigoBot.push(`        goto=${JSON.stringify(nodoIdName[arista.target])},`);
      }

      let sets = '';
      for (const fieldSet of nodo.data.sets) {
        if (sets) {
          sets += ', ';
        }
        sets += `${JSON.stringify(fieldSet.field)}: ${fieldSet.value}`;
      }
      if (sets) {
        codigoBot.push(`        sets={${sets}},`);
      }

      if (nodo.data.knowledge) {
        codigoBot.push(`        knowledge=${baseIdName[nodo.data.knowledge]},`);
        codigoBot.push(`        knowledge_top_k=${nodo.data.knowledgeTopK},`);
      }

      if (nodo.data.tools.length > 0) {
        if(nodo.data.parallelToolCalls) {
          codigoBot.push('        parallel_tool_calls=True,');
        } else {
          codigoBot.push('        parallel_tool_calls=False,');
        }
      }

      let clearIntent = '';
      for (const id of nodo.data.clearIntent) {
        if (clearIntent) {
          clearIntent += ', ';
        }
        clearIntent += JSON.stringify(nodoIdName[id]);
      }
      if (clearIntent) {
        codigoBot.push(`        clear_intent=[${clearIntent}],`);
      }

      if (nodo.id === idEntrada) {
        codigoBot.push('        entry=True,');
      }

      codigoBot.push('    )');
    }

    // add_intent_node(name, intents, default, prompt, sticky_intentions, entry)
    if (nodo.type === 'intent') {
      codigoBot.push('    .add_intent_node(');
      codigoBot.push(`        name=${JSON.stringify(nodo.data.name)},`);

      let intents = '';
      for (const intent of nodo.data.intents) {
        if (intents) {
          intents += ', ';
        }
        intents += `${JSON.stringify(intent.name)}: ${JSON.stringify(nodoIdName[intent.target])}`;
      }
      codigoBot.push(`        intents={${intents}},`);

      codigoBot.push(`        default=${JSON.stringify(nodoIdName[nodo.data.default])},`);
      codigoBot.push(`        prompt=${JSON.stringify(nodo.data.prompt)},`);

      let stickyIntentions = '';
      for (const intent of nodo.data.intents) {
        if (intent.sticky) {
          if (stickyIntentions) {
            stickyIntentions += ', ';
          }
          stickyIntentions += JSON.stringify(intent.name);
        }
      }
      if (stickyIntentions) {
        codigoBot.push(`        sticky_intentions=[${stickyIntentions}],`);
      }

      if (nodo.id === idEntrada) {
        codigoBot.push('        entry=True,');
      }

      codigoBot.push('    )');
    }

    // add_action_node(name, action, resets, goto, clear_intent, entry)
    if (nodo.type === 'action') {
      codigoBot.push('    .add_action_node(');
      codigoBot.push(`        name=${JSON.stringify(nodo.data.name)},`);
      codigoBot.push(`        action=${nodo.data.name}_action,`);

      let resets = '';
      for (const fieldReset of nodo.data.resets) {
        if (resets) {
          resets += ', ';
        }
        resets += `${JSON.stringify(fieldReset.field)}: ${fieldReset.value}`;
      }
      if (resets) {
        codigoBot.push(`        resets={${resets}},`);
      }

      const arista = aristas.find((arista) => arista.source === nodo.id);
      if (arista) {
        codigoBot.push(`        goto=${JSON.stringify(nodoIdName[arista.target])},`);
      }

      let clearIntent = '';
      for (const id of nodo.data.clearIntent) {
        if (clearIntent) {
          clearIntent += ', ';
        }
        clearIntent += JSON.stringify(nodoIdName[id]);
      }
      if (clearIntent) {
        codigoBot.push(`        clear_intent=[${clearIntent}],`);
      }

      if (nodo.id === idEntrada) {
        codigoBot.push('        entry=True,');
      }

      codigoBot.push('    )');
    }

    // add_bot_node(name, bot, goto, clear_intent, entry)
    if (nodo.type === 'bot') {
      codigoBot.push('    .add_bot_node(');
      codigoBot.push(`        name=${JSON.stringify(nodo.data.name)},`);
      codigoBot.push(`        bot=bot_${nodo.data.bot},`);

      const arista = aristas.find((arista) => arista.source === nodo.id);
      if (arista) {
        codigoBot.push(`        goto=${JSON.stringify(nodoIdName[arista.target])},`);
      }

      let clearIntent = '';
      for (const id of nodo.data.clearIntent) {
        if (clearIntent) {
          clearIntent += ', ';
        }
        clearIntent += JSON.stringify(nodoIdName[id]);
      }
      if (clearIntent) {
        codigoBot.push(`        clear_intent=[${clearIntent}],`);
      }

      if (nodo.id === idEntrada) {
        codigoBot.push('        entry=True,');
      }

      codigoBot.push('    )');
    }
  }

  // with_summarization(threshold, keep)
  if (config.summarizeEnabled) {
    codigoBot.push(`    .with_summarization(threshold=${config.threshold}, keep=${config.keep})`);
  }

  // with_sqlite_memory(db_path)
  if (config.sqliteMemory) {
    codigoBot.push(`    .with_sqlite_memory(${JSON.stringify(config.dbPath)})`);
  }

  codigoBot.push('    .build()');
  codigoBot.push(')');
  codigoBot.push('');

  codigoBot.push('if __name__ == "__main__":');
  codigoBot.push(`    bot.chat(console=True, welcome_message=${JSON.stringify(config.welcomeMessage)})`);
  codigoBot.push('');

  return codigoBot.join('\n');
}
