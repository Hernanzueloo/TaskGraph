/**
 * En este archivo se define la generación del código Python del bot diseñado en el editor.
 */

import { camposElegibles } from './BotConfig.ts';
import type { BotConfig } from './BotConfig.ts';

// TODO generar el código de las herramientas, las bases de conocimiento y los nodos

/**
 * Genera el código Python que construye el bot con la librería.
 *
 * Args:
 *     config: configuración del bot.
 *
 * Returns:
 *     string: código Python del bot.
 */
export function generarCodigo(config: BotConfig): string {
  const lineas: string[] = [];

  // Cabecera del archivo
  lineas.push('"""');
  lineas.push(`Chatbot ${config.name} generado con el editor gráfico.`);
  lineas.push('Este archivo tiene que estar en la carpeta Libreria para poder importar la librería.');
  lineas.push('"""');
  lineas.push('');
  lineas.push('from src import TaskBotBuilder');
  lineas.push('');

  // TaskBotBuilder(model, provider, temperature)
  lineas.push('bot = (');
  lineas.push('    TaskBotBuilder(');
  lineas.push(`        model=${JSON.stringify(config.model)},`);
  lineas.push(`        provider=${JSON.stringify(config.provider)},`);
  lineas.push(`        temperature=${config.temperature},`);
  lineas.push('    )');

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
    lineas.push(`    .with_state(${argumentos})`);
  }

  // with_summarization(threshold, keep)
  if (config.summarization) {
    lineas.push(`    .with_summarization(threshold=${config.threshold}, keep=${config.keep})`);
  }

  // with_sqlite_memory(db_path)
  if (config.sqliteMemory) {
    lineas.push(`    .with_sqlite_memory(${JSON.stringify(config.dbPath)})`);
  }

  lineas.push('    .build()');
  lineas.push(')');
  lineas.push('');

  // Conversación por consola
  lineas.push('if __name__ == "__main__":');
  lineas.push(`    bot.chat(console=True, welcome_message=${JSON.stringify(config.welcomeMessage)})`);
  lineas.push('');

  return lineas.join('\n');
}
