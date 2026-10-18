/**
 * En este archivo se define el panel de la derecha que permite editar la herramienta seleccionada.
 */

import type { ReactElement } from 'react';
import { camposElegibles } from './BotConfig.ts';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool, ToolCustom, ToolSave, ToolSearch, ToolSet, ToolSql } from './Tools.ts';
import './RightPanel.css';

// Properties que recibe el panel
type PropertiesRightPanelTool = {
  herramienta: Tool;                     // Herramienta seleccionada
  camposEstado: string[];                // Campos extra del estado
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
  borrar: () => void;                    // Función para borrar la herramienta
};

/**
 * Panel con los parámetros de la herramienta seleccionada.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar la herramienta modificada.
 *     borrar: función para borrar la herramienta.
 */
export function RightPanelTool({ herramienta, camposEstado, guardar, borrar }: PropertiesRightPanelTool) {
  let textoTipo = ''; // Texto que describe el tipo de la herramienta
  for (const tipo of TOOL_TYPES) {
    if (tipo.tipo === herramienta.type) {
      textoTipo = tipo.texto;
    }
  }

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Herramienta</div>
      <div className="right-panel-vacio">{textoTipo}</div>

      {/* name */}
      <label className="right-panel-campo">
        Nombre
        <input
          value={herramienta.name}
          onChange={(evento) => guardar({ ...herramienta, name: evento.target.value })}
        />
      </label>

      {/* description */}
      <label className="right-panel-campo">
        Descripción (para que el LLM sepa cuándo y cómo usarla)
        <textarea
          value={herramienta.description}
          onChange={(evento) => guardar({ ...herramienta, description: evento.target.value })}
        />
      </label>

      {/* Parámetros de cada herramienta */}
      {herramienta.type === 'save' && <SeccionSave herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}
      {herramienta.type === 'set' && <SeccionSet herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}
      {herramienta.type === 'sql' && <SeccionSql herramienta={herramienta} guardar={guardar} />}
      {herramienta.type === 'search' && <SeccionSearch herramienta={herramienta} guardar={guardar} />}
      {herramienta.type === 'custom' && <SeccionCustom herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}

      <button className="right-panel-boton right-panel-boton-borrar" onClick={borrar}>Borrar herramienta</button>
    </div>
  );
}

// ------------------------------------------------------
// tool_save
// ------------------------------------------------------

// Properties que recibe la sección de tool_save
type PropertiesSeccionSave = {
  herramienta: ToolSave;                 // Herramienta seleccionada
  camposEstado: string[];                // Campos extra del estado
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
};

/**
 * Zona del panel para editar los parámetros de una tool_save.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar la herramienta modificada.
 */
function SeccionSave({ herramienta, camposEstado, guardar }: PropertiesSeccionSave) {
  return (
    <>
      <div className="right-panel-seccion">Guardar un valor</div>

      {/* field */}
      <label className="right-panel-campo">
        Campo del estado en el que se guarda el valor
        <select
          value={herramienta.field}
          onChange={(evento) => guardar({ ...herramienta, field: evento.target.value })}
        >
          <option value=""></option>
          {opcionesCampos(camposEstado)}
        </select>
      </label>

      {/* tipo */}
      <label className="right-panel-campo">
        Tipo del valor
        <select
          value={herramienta.tipo}
          onChange={(evento) => guardar({ ...herramienta, tipo: evento.target.value })}
        >
          <option value="str">Texto (str)</option>
          <option value="int">Número entero (int)</option>
          <option value="float">Número decimal (float)</option>
          <option value="bool">Verdadero o falso (bool)</option>
        </select>
      </label>

      {/* options */}
      <div className="right-panel-seccion">Opciones admitidas</div>
      <div className="right-panel-ayuda">Si no se añade ninguna, se admite cualquier valor. Se escriben sin comillas.</div>

      <ListaTextos
        lista={herramienta.options}
        placeholder="Opción"
        textoBoton="Añadir opción"
        guardar={(options) => guardar({ ...herramienta, options: options })}
      />

      {/* validator */}
      <div className="right-panel-seccion">Validador</div>

      <label className="right-panel-campo">
        Cuerpo de la función que valida el valor (recibe valor y devuelve "" si es válido o el mensaje de error). Si se deja vacío, no hay validador
        <textarea
          className="right-panel-codigo"
          value={herramienta.validator}
          spellCheck={false}    // No busca faltas de ortografía
          onChange={(evento) => guardar({ ...herramienta, validator: evento.target.value })}
        />
      </label>
    </>
  );
}

// ------------------------------------------------------
// tool_set
// ------------------------------------------------------

// Properties que recibe la sección de tool_set
type PropertiesSeccionSet = {
  herramienta: ToolSet;                  // Herramienta seleccionada
  camposEstado: string[];                // Campos extra del estado
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
};

/**
 * Zona del panel para editar los parámetros de una tool_set.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar la herramienta modificada.
 */
function SeccionSet({ herramienta, camposEstado, guardar }: PropertiesSeccionSet) {
  return (
    <>
      <div className="right-panel-seccion">Fijar un valor</div>

      {/* field */}
      <label className="right-panel-campo">
        Campo del estado en el que se guarda el valor
        <select
          value={herramienta.field}
          onChange={(evento) => guardar({ ...herramienta, field: evento.target.value })}
        >
          <option value=""></option>
          {opcionesCampos(camposEstado)}
        </select>
      </label>

      {/* value */}
      <label className="right-panel-campo">
        Valor que se guarda (escrito como en Python: True, None, 0, "texto"...)
        <input
          value={herramienta.value}
          onChange={(evento) => guardar({ ...herramienta, value: evento.target.value })}
        />
      </label>
    </>
  );
}

// ------------------------------------------------------
// tool_sql
// ------------------------------------------------------

// Properties que recibe la sección de tool_sql
type PropertiesSeccionSql = {
  herramienta: ToolSql;                  // Herramienta seleccionada
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
};

/**
 * Zona del panel para editar los parámetros de una tool_sql.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     guardar: función para guardar la herramienta modificada.
 */
function SeccionSql({ herramienta, guardar }: PropertiesSeccionSql) {
  return (
    <>
      <div className="right-panel-seccion">Consulta SQL</div>

      {/* database */}
      <label className="right-panel-campo">
        Archivo de la base de datos SQLite
        <input
          value={herramienta.database}
          placeholder="base_de_datos.db"
          onChange={(evento) => guardar({ ...herramienta, database: evento.target.value })}
        />
      </label>

      {/* query */}
      <label className="right-panel-campo">
        Comando SQL (SELECT, INSERT, UPDATE o DELETE) con un ? por cada variable
        <textarea
          className="right-panel-codigo"
          value={herramienta.query}
          spellCheck={false}    // No busca faltas de ortografía
          onChange={(evento) => guardar({ ...herramienta, query: evento.target.value })}
        />
      </label>

      {/* rows */}
      <label className="right-panel-campo">
        Número máximo de filas que se devuelven (sólo en los SELECT)
        <input
          type="number"
          min={1}
          value={herramienta.rows}
          onChange={(evento) => guardar({ ...herramienta, rows: Number(evento.target.value) })}
        />
      </label>

      {/* variables */}
      <div className="right-panel-seccion">Variables</div>
      <div className="right-panel-ayuda">Una por cada ? del comando y en el mismo orden. Las rellena el LLM.</div>

      <ListaTextos
        lista={herramienta.variables}
        placeholder="Nombre de la variable"
        textoBoton="Añadir variable"
        guardar={(variables) => guardar({ ...herramienta, variables: variables })}
      />
    </>
  );
}

// ------------------------------------------------------
// tool_search
// ------------------------------------------------------

// Properties que recibe la sección de tool_search
type PropertiesSeccionSearch = {
  herramienta: ToolSearch;               // Herramienta seleccionada
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
};

/**
 * Zona del panel para editar los parámetros de una tool_search.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     guardar: función para guardar la herramienta modificada.
 */
function SeccionSearch({ herramienta, guardar }: PropertiesSeccionSearch) {
  return (
    <>
      <div className="right-panel-seccion">Búsqueda web</div>

      {/* max_results */}
      <label className="right-panel-campo">
        Número máximo de páginas que se devuelven (de 1 a 20)
        <input
          type="number"
          min={1}
          max={20}
          value={herramienta.maxResults}
          onChange={(evento) => guardar({ ...herramienta, maxResults: Number(evento.target.value) })}
        />
      </label>

      {/* include_domains */}
      <div className="right-panel-seccion">Dominios</div>
      <div className="right-panel-ayuda">La búsqueda se limita a estos dominios. Si no se añade ninguno, se busca en toda la web.</div>

      <ListaTextos
        lista={herramienta.includeDomains}
        placeholder="ejemplo.es"
        textoBoton="Añadir dominio"
        guardar={(includeDomains) => guardar({ ...herramienta, includeDomains: includeDomains })}
      />
    </>
  );
}

// ------------------------------------------------------
// tool_custom
// ------------------------------------------------------

// Properties que recibe la sección de tool_custom
type PropertiesSeccionCustom = {
  herramienta: ToolCustom;               // Herramienta seleccionada
  camposEstado: string[];                // Campos extra del estado
  guardar: (herramienta: Tool) => void;  // Función para guardar la herramienta modificada
};

/**
 * Zona del panel para editar los parámetros de una tool_custom.
 *
 * Args:
 *     herramienta: herramienta seleccionada.
 *     camposEstado: campos extra del estado.
 *     guardar: función para guardar la herramienta modificada.
 */
function SeccionCustom({ herramienta, camposEstado, guardar }: PropertiesSeccionCustom) {
  return (
    <>
      <div className="right-panel-seccion">Función personalizada</div>

      {/* func */}
      <label className="right-panel-campo">
        Función completa en Python. El LLM rellena sus parámetros (con su tipo), salvo state, que recibe el estado del bot
        <textarea
          className="right-panel-codigo"
          value={herramienta.func}
          spellCheck={false}    // No busca faltas de ortografía
          onChange={(evento) => guardar({ ...herramienta, func: evento.target.value })}
        />
      </label>

      {/* field */}
      <label className="right-panel-campo">
        Campo del estado en el que se guarda lo que devuelve (en blanco para no guardarlo)
        <select
          value={herramienta.field}
          onChange={(evento) => guardar({ ...herramienta, field: evento.target.value })}
        >
          <option value=""></option>
          {opcionesCampos(camposEstado)}
        </select>
      </label>
    </>
  );
}

// ------------------------------------------------------
// Componentes auxiliares
// ------------------------------------------------------

/**
 * Crea una opción de lista desplegable por cada campo extra del estado.
 *
 * Args:
 *     camposEstado: campos extra del estado.
 *
 * Returns:
 *     ReactElement[]: opciones de la lista desplegable.
 */
function opcionesCampos(camposEstado: string[]): ReactElement[] {
  const opciones: ReactElement[] = [];
  for (const campo of camposElegibles(camposEstado)) {
    opciones.push(
      <option key={campo} value={campo}>{campo}</option>
    );
  }
  return opciones;
}

// Properties que recibe la lista de textos
type PropertiesListaTextos = {
  lista: string[];                        // Textos de la lista
  placeholder: string;                    // Texto de ejemplo para los cuadros vacíos
  textoBoton: string;                     // Texto del botón para añadir un elemento
  guardar: (lista: string[]) => void;     // Función para guardar la lista nueva
};

/**
 * Lista editable de textos.
 *
 * Args:
 *     lista: textos de la lista.
 *     placeholder: texto de ejemplo para los cuadros vacíos.
 *     textoBoton: texto del botón para añadir un elemento.
 *     guardar: función para guardar la lista nueva.
 */
function ListaTextos({ lista, placeholder, textoBoton, guardar }: PropertiesListaTextos) {

  /**
   * Cambia un texto de la lista.
   *
   * Args:
   *     posicion: posición del texto en la lista.
   *     valor: texto nuevo.
   */
  function cambiarTexto(posicion: number, valor: string) {
    const listaNueva = [...lista];
    listaNueva[posicion] = valor;
    guardar(listaNueva);
  }

  /**
   * Borra un texto de la lista.
   *
   * Args:
   *     posicion: posición del texto en la lista.
   */
  function borrarTexto(posicion: number) {
    const listaNueva = [...lista];
    listaNueva.splice(posicion, 1);   // Se borra 1 elemento a partir de posicion
    guardar(listaNueva);
  }

  // Se crea una fila por cada texto
  const filas: ReactElement[] = [];
  for (const [posicion, texto] of lista.entries()) {
    filas.push(
      <div key={posicion} className="right-panel-fila">
        <input
          value={texto}
          placeholder={placeholder}
          onChange={(evento) => cambiarTexto(posicion, evento.target.value)}
        />
        <button onClick={() => borrarTexto(posicion)}>✕</button>
      </div>
    );
  }

  return (
    <>
      {filas}
      <button className="right-panel-boton" onClick={() => guardar([...lista, ''])}>{textoBoton}</button>
    </>
  );
}
