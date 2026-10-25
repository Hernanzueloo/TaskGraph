/**
 * En este archivo se definen las bases de conocimiento (RAG).
 */

export type KnowledgeBase = {
  id: string;
  name: string;               // nombre de la base.
  source: 'path' | 'list';    // método para obtener los documentos.
  path: string;               // path del archivo de texto con los documentos.
  documents: string;          // documentos separados por una línea en blanco.
  provider: string;           // proveedor de embeddings.
  model: string;              // modelo de embeddings.
};

// Variable con los proveedores de embeddings
export const EMBEDDINGS_PROVIDERS = [
  { provider: 'openai', texto: 'OpenAI', modelo: 'text-embedding-3-small', apiKey: 'OPENAI_API_KEY' },
  { provider: 'local', texto: 'Local', modelo: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: '' },
  { provider: 'huggingface', texto: 'Hugging Face', modelo: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: 'HUGGINGFACEHUB_API_TOKEN' },
];
