/**
 * En este archivo se define la generación del código Python del bot diseñado en el editor.
 */

import type { Edge } from '@xyflow/react';
import { camposValid, entryNode } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import type { KnowledgeBase } from './Knowledge.ts';
import type { CustomNode } from './Nodes.tsx';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool } from './Tools.ts';

// TODO revisar el código para ver si define un bot válido
/**
 * Genera el código Python que construye el bot con la librería.
 *
 * Args:
 *     config: configuración del bot.
 *     nodos: nodos del lienzo.
 *     aristas: aristas del lienzo creadas por el usuario.
 *     tools: tools del proyecto.
 *     bases: bases de conocimiento del proyecto.
 *
 * Returns:
 *     string: código Python del bot.
 */
export function generarCodigo(config: BotConfig, nodos: CustomNode[], aristas: Edge[], tools: Tool[], bases: KnowledgeBase[]): string {
  const codigoBot: string[] = [];

  // Cabecera del archivo
  codigoBot.push('"""');
  codigoBot.push(`Chatbot ${config.name} generado con el editor gráfico.`);
  codigoBot.push('Este archivo tiene que estar en la carpeta Libreria para poder importar la librería.');
  codigoBot.push('"""');
  codigoBot.push('');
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
    // tool_save(field, description, name, tipo, options, validator)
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
      codigoBot.push(`    tipo=${tool.tipo},`);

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
      // Sacar el nombre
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
        if (intent.target) {
          if (intents) {
            intents += ', ';
          }
          intents += `${JSON.stringify(intent.name)}: ${JSON.stringify(nodoIdName[intent.target])}`;
        }
      }
      codigoBot.push(`        intents={${intents}},`);

      codigoBot.push(`        default=${JSON.stringify(nodoIdName[nodo.data.default] ?? '')},`);
      codigoBot.push(`        prompt=${JSON.stringify(nodo.data.prompt)},`);

      let stickyIntentions = '';
      for (const intent of nodo.data.intents) {
        if (intent.target && intent.sticky) {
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

  // Conversación por consola
  codigoBot.push('if __name__ == "__main__":');
  codigoBot.push(`    bot.chat(console=True, welcome_message=${JSON.stringify(config.welcomeMessage)})`);
  codigoBot.push('');

  return codigoBot.join('\n');
}
