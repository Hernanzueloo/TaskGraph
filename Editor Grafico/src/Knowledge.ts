/**
 * En este archivo se definen las bases de conocimiento (RAG).
 */

export type KnowledgeBase = {
  id: string;
  name: string;               // nombre de la base.
  source: 'path' | 'list';    // método para obtener los documentos.
  path: string;               // path del archivo de texto con los documentos.
  documents: string;          // cadenas de texto que componen la base de conocimiento (separadas por una línea en blanco).
  provider: string;           // nombre del proveedor (soportados openai, local y huggingface).
  model: string;              // nombre del modelo de embeddings (hay uno por defecto).
};

// Variable con los proveedores de embeddings
export const EMBEDDINGS_PROVIDERS = [
  { provider: 'openai', texto: 'OpenAI', model: 'text-embedding-3-small', apiKey: 'OPENAI_API_KEY' },
  { provider: 'local', texto: 'Local', model: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: '' },
  { provider: 'huggingface', texto: 'Hugging Face', model: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: 'HUGGINGFACEHUB_API_TOKEN' },
];
