/**
 * En este archivo se define la generación del código Python del bot diseñado en el editor.
 */

import type { Edge } from '@xyflow/react';
import { camposElegibles, nodoDeEntrada } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';
import type { CustomNode } from './Nodes.tsx';

// TODO generar el código de las herramientas, las bases de conocimiento, las tools y knowledge
// TODO revisar el código para ver si define un bot válido
/**
 * Genera el código Python que construye el bot con la librería.
 *
 * Args:
 *     config: configuración del bot.
 *     nodos: nodos del lienzo.
 *     aristas: aristas del lienzo creadas por el usuario.
 *
 * Returns:
 *     string: código Python del bot.
 */
export function generarCodigo(config: BotConfig, nodos: CustomNode[], aristas: Edge[]): string {
  const codigoBot: string[] = [];

  // Cabecera del archivo
  codigoBot.push('"""');
  codigoBot.push(`Chatbot ${config.name} generado con el editor gráfico.`);
  codigoBot.push('Este archivo tiene que estar en la carpeta Libreria para poder importar la librería.');
  codigoBot.push('"""');
  codigoBot.push('');
  codigoBot.push('from src import TaskBotBuilder');

  // Imports de los subchatbots
  const importSubchatbot: string[] = [];
  for (const nodo of nodos) {
    if (nodo.type === 'bot' && !importSubchatbot.includes(nodo.data.bot)) {
      codigoBot.push(`from ${nodo.data.bot} import bot as bot_${nodo.data.bot}`);
      importSubchatbot.push(nodo.data.bot);
    }
  }
  codigoBot.push('');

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
  const campos = camposElegibles(config.stateFields);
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

  const idEntrada = nodoDeEntrada(config, nodos);

  // add_node
  for (const nodo of nodos) {
    // add_chatbot_node(name, prompt, required_fields, goto, sets, clear_intent, entry)
    if (nodo.type === 'chatbot') {
      codigoBot.push('    .add_chatbot_node(');
      codigoBot.push(`        name=${JSON.stringify(nodo.data.name)},`);
      codigoBot.push(`        prompt=${JSON.stringify(nodo.data.prompt)},`);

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
      for (const intencion of nodo.data.intents) {
        if (intencion.target) {
          if (intents) {
            intents += ', ';
          }
          intents += `${JSON.stringify(intencion.name)}: ${JSON.stringify(nodoIdName[intencion.target])}`;
        }
      }
      codigoBot.push(`        intents={${intents}},`);

      codigoBot.push(`        default=${JSON.stringify(nodoIdName[nodo.data.default] ?? '')},`);
      codigoBot.push(`        prompt=${JSON.stringify(nodo.data.prompt)},`);

      let stickyIntentions = '';
      for (const intencion of nodo.data.intents) {
        if (intencion.target && intencion.sticky) {
          if (stickyIntentions) {
            stickyIntentions += ', ';
          }
          stickyIntentions += JSON.stringify(intencion.name);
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
  if (config.summarization) {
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
