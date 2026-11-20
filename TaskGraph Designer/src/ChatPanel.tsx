/**
 * En este archivo se define la ventana de chat para probar el bot diseñado.
 */

import { useState } from 'react';
import './ChatPanel.css';

export const URL_SERVER = 'http://127.0.0.1:8000';

type MensajeChat = {
  autor: 'user' | 'bot' | 'error';
  texto: string;
};

type ChatPanelProps = {
  estado: 'loading' | 'listo' | 'error';
  error: string;
  msgInic: string;
  cerrar: () => void;
};

/**
 * Ventana de chat para conversar con el bot.
 */
export function ChatPanel({ estado, error, msgInic, cerrar }: ChatPanelProps) {
  const [mensajes, setMensajes] = useState<MensajeChat[]>([]);
  const [texto, setTexto] = useState('');
  const [esperando, setEsperando] = useState(false);
  const [threadId, setThreadId] = useState(() => crypto.randomUUID());

  /**
   * Manda el mensaje al bot y guarda su respuesta.
   */
  async function enviar() {
    const mensaje = texto.trim();
    if (!mensaje || esperando) {
      return;
    }

    setMensajes((actuales) => [...actuales, { autor: 'user', texto: mensaje }]);
    setTexto('');
    setEsperando(true);

    let respuestaBot: MensajeChat;
    try {
      const respuesta = await fetch(`${URL_SERVER}/new_msg`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: mensaje, thread_id: threadId }),
      });
      const datos = await respuesta.json();

      if (!respuesta.ok) {
        respuestaBot = { autor: 'error', texto: datos.detail };
      } else if (datos.reply) {
        respuestaBot = { autor: 'bot', texto: datos.reply };
      } else {
        respuestaBot = { autor: 'error', texto: 'El bot no ha respondido nada.' };
      }
    } catch {
      respuestaBot = { autor: 'error', texto: 'Servidor desconectado. Ejecuta "uvicorn server:app" desde la carpeta TaskGraph.' };
    }

    setMensajes((actuales) => [...actuales, respuestaBot]);
    setEsperando(false);
  }

  /**
   * Borra la conversación.
   */
  function borrarConv() {
    setMensajes([]);
    setThreadId(crypto.randomUUID());
  }

  return (
    <div className="chat">
      <div className="chat-cabecera">
        <span className="chat-titulo">Probar chatbot</span>
        <button onClick={borrarConv} disabled={estado !== 'listo' || esperando}>Nueva conversación</button>
        <button onClick={cerrar}>Cerrar</button>
      </div>

      <div className="chat-mensajes">
        {estado === 'loading' && <div className="chat-aviso">Preparando tu chatbot...</div>}
        {estado === 'error' && <div className="chat-mensaje chat-mensaje-error">{error}</div>}
        {estado === 'listo' && msgInic && <div className="chat-mensaje chat-mensaje-bot">{msgInic}</div>}

        {mensajes.map((mensaje, indice) => (
          <div key={indice} className={`chat-mensaje chat-mensaje-${mensaje.autor}`}>{mensaje.texto}</div>
        ))}

        {esperando && <div className="chat-aviso">Escribiendo...</div>}
      </div>

      <div className="chat-entrada">
        <input
          value={texto}
          onChange={(evento) => (setTexto(evento.target.value))}
          onKeyDown={(evento) => {
            if (evento.key === 'Enter') {
              enviar();
            }
          }}
          placeholder="Escribe un mensaje"
          disabled={estado !== 'listo'}
        />
        <button onClick={enviar} disabled={estado !== 'listo' || esperando}>Enviar</button>
      </div>
    </div>
  );
}
