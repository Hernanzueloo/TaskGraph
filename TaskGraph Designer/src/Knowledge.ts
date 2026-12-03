// Bases de conocimiento (RAG)

export type KnowledgeBase = {
  id: string;
  name: string;
  source: 'path' | 'list';    // leer los documentos de un archivo o escribirlos a mano
  path: string;
  documents: string;          // separados por 2 saltos de línea
  provider: string;           // openai, local o huggingface
  model: string;              // vacío = el de por defecto del proveedor
  apiKey: string;
  apiKeyEnv: boolean;         // true si la API Key está en las variables de entorno
};

export const EMBEDDINGS_PROVIDERS = [
  { provider: 'openai', texto: 'OpenAI', model: 'text-embedding-3-small', apiKey: 'OPENAI_API_KEY' },
  { provider: 'local', texto: 'Local', model: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: '' },
  { provider: 'huggingface', texto: 'Hugging Face', model: 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', apiKey: 'HUGGINGFACEHUB_API_TOKEN' },
];
