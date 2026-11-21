import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import { App } from './App.tsx';

const root = document.getElementById('root');

if (!root) {
  throw new Error("index.html no tiene root.");
}

// StrictMode ejecuta los componentes dos veces mientras se desarrolla, para detectar errores
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
