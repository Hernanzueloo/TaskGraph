/**
 * En este archivo se arranca la web: React dibuja el componente App dentro del elemento con id "root" de index.html.
 */

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import { App } from './App.tsx';

// Elemento de index.html dentro del que se dibuja toda la web
const elementoRaiz = document.getElementById('root');

// Se lanza una excepción si index.html no tiene root
if (!elementoRaiz) {
  throw new Error("index.html no tiene root.");
}

// StrictMode ejecuta los componentes dos veces mientras se desarrolla, para detectar errores
createRoot(elementoRaiz).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
