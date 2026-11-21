// Panel derecho para editar la herramienta seleccionada. Hay una sección por cada tipo de tool.

import type { ReactElement } from 'react';
import { camposValid } from './BotConfig.ts';
import { TOOL_TYPES } from './Tools.ts';
import type { Tool, ToolCustom, ToolSave, ToolSearch, ToolSet, ToolSql } from './Tools.ts';
import './RightPanel.css';

type RightPanelToolProps = {
  herramienta: Tool;
  camposEstado: string[];
  guardar: (herramienta: Tool) => void;
  borrar: () => void;
};

export function RightPanelTool({ herramienta, camposEstado, guardar, borrar }: RightPanelToolProps) {
  let textoTipo = '';
  for (const tipo of TOOL_TYPES) {
    if (tipo.tipo === herramienta.type) {
      textoTipo = tipo.texto;
    }
  }

  return (
    <div className="right-panel">
      <div className="right-panel-titulo">Herramienta</div>
      <div className="right-panel-empty">{textoTipo}</div>

      <label className="right-panel-campo">
        Nombre
        <input
          value={herramienta.name}
          onChange={(evento) => guardar({ ...herramienta, name: evento.target.value })}
        />
      </label>

      <label className="right-panel-campo">
        Descripción (para que el LLM sepa cuándo y cómo usarla)
        <textarea
          value={herramienta.description}
          onChange={(evento) => guardar({ ...herramienta, description: evento.target.value })}
        />
      </label>

      {herramienta.type === 'save' && <SectionSave herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}
      {herramienta.type === 'set' && <SectionSet herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}
      {herramienta.type === 'sql' && <SectionSql herramienta={herramienta} guardar={guardar} />}
      {herramienta.type === 'search' && <SectionSearch herramienta={herramienta} guardar={guardar} />}
      {herramienta.type === 'custom' && <SectionCustom herramienta={herramienta} camposEstado={camposEstado} guardar={guardar} />}

      <button className="right-panel-boton right-panel-boton-borrar" onClick={borrar}>Borrar herramienta</button>
    </div>
  );
}

// tool_save

type SectionSaveProps = {
  herramienta: ToolSave;
  camposEstado: string[];
  guardar: (herramienta: Tool) => void;
};

function SectionSave({ herramienta, camposEstado, guardar }: SectionSaveProps) {
  return (
    <>
      <div className="right-panel-seccion">Guardar un valor</div>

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

      <div className="right-panel-seccion">Opciones admitidas</div>
      <div className="right-panel-ayuda">Si no se añade ninguna, se admite cualquier valor. Se escriben sin comillas.</div>

      <ListaTextos
        lista={herramienta.options}
        placeholder="Opción"
        textoBoton="Añadir opción"
        guardar={(options) => guardar({ ...herramienta, options: options })}
      />

      {/* Sólo el cuerpo, CodeGenerator pone la cabecera def <nombre>_validator(value): */}
      <div className="right-panel-seccion">Validador</div>

      <label className="right-panel-campo">
        Cuerpo de la función que valida el valor (recibe value y devuelve "" si es válido o el mensaje de error). Si se deja vacío, no hay validador
        <textarea
          className="right-panel-codigo"
          value={herramienta.validator}
          spellCheck={false}
          onChange={(evento) => guardar({ ...herramienta, validator: evento.target.value })}
        />
      </label>
    </>
  );
}

// tool_set

type SectionSetProps = {
  herramienta: ToolSet;
  camposEstado: string[];
  guardar: (herramienta: Tool) => void;
};

function SectionSet({ herramienta, camposEstado, guardar }: SectionSetProps) {
  return (
    <>
      <div className="right-panel-seccion">Fijar un valor</div>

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

// tool_sql

type SectionSqlProps = {
  herramienta: ToolSql;
  guardar: (herramienta: Tool) => void;
};

function SectionSql({ herramienta, guardar }: SectionSqlProps) {
  return (
    <>
      <div className="right-panel-seccion">Consulta SQL</div>

      <label className="right-panel-campo">
        Archivo de la base de datos SQLite
        <input
          value={herramienta.database}
          placeholder="base_de_datos.db"
          onChange={(evento) => guardar({ ...herramienta, database: evento.target.value })}
        />
      </label>

      <label className="right-panel-campo">
        Comando SQL (SELECT, INSERT, UPDATE o DELETE) con un ? por cada variable
        <textarea
          className="right-panel-codigo"
          value={herramienta.query}
          spellCheck={false}
          onChange={(evento) => guardar({ ...herramienta, query: evento.target.value })}
        />
      </label>

      <label className="right-panel-campo">
        Número máximo de filas que se devuelven (sólo en los SELECT)
        <input
          type="number"
          min={1}
          value={herramienta.rows}
          onChange={(evento) => guardar({ ...herramienta, rows: Number(evento.target.value) })}
        />
      </label>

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

// tool_search

type SectionSearchProps = {
  herramienta: ToolSearch;
  guardar: (herramienta: Tool) => void;
};

function SectionSearch({ herramienta, guardar }: SectionSearchProps) {
  return (
    <>
      <div className="right-panel-seccion">Búsqueda web</div>

      {/* El máximo de 20 lo pone Tavily (MAX_SEARCH_RESULTS en tools.py) */}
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

// tool_custom

type SectionCustomProps = {
  herramienta: ToolCustom;
  camposEstado: string[];
  guardar: (herramienta: Tool) => void;
};

function SectionCustom({ herramienta, camposEstado, guardar }: SectionCustomProps) {
  return (
    <>
      <div className="right-panel-seccion">Función personalizada</div>

      <label className="right-panel-campo">
        Función completa en Python. El LLM rellena sus parámetros (con su tipo), salvo state, que recibe el estado del bot
        <textarea
          className="right-panel-codigo"
          value={herramienta.func}
          spellCheck={false}
          onChange={(evento) => guardar({ ...herramienta, func: evento.target.value })}
        />
      </label>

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

function opcionesCampos(camposEstado: string[]): ReactElement[] {
  const opciones: ReactElement[] = [];
  for (const campo of camposValid(camposEstado)) {
    opciones.push(
      <option key={campo} value={campo}>{campo}</option>
    );
  }
  return opciones;
}

type ListaTextosProps = {
  lista: string[];
  placeholder: string;
  textoBoton: string;
  guardar: (lista: string[]) => void;
};

// Lista de textos con botón de borrar, options, variables e include_domains
function ListaTextos({ lista, placeholder, textoBoton, guardar }: ListaTextosProps) {

  function cambiarTexto(posicion: number, valor: string) {
    const listaNew = [...lista];
    listaNew[posicion] = valor;
    guardar(listaNew);
  }

  function borrarTexto(posicion: number) {
    const listaNew = [...lista];
    listaNew.splice(posicion, 1);
    guardar(listaNew);
  }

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
