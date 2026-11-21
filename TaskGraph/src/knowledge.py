"""
Base de conocimiento (RAG) para los chatbot nodes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List

from langchain_core.vectorstores import InMemoryVectorStore

def get_embeddings_model(provider: str = "openai", model: str = "") -> Any:
    """
    Devuelve el modelo de embeddings para una KnowledgeBase.

    Args:
        provider: openai, local o huggingface. Con openai hace falta OPENAI_API_KEY, con huggingface HUGGINGFACEHUB_API_TOKEN, local no necesita API Key.
        model: si se deja vacío se usa uno por defecto.

    Raises:
        ValueError: si el proveedor no está soportado.
    """
    provider = provider.lower()
    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        if not model:
            model = "text-embedding-3-small"
        return OpenAIEmbeddings(model=model)

    elif provider == "local":
        from langchain_community.embeddings import FastEmbedEmbeddings
        if not model:
            model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        return FastEmbedEmbeddings(model_name=model)

    elif provider == "huggingface":
        from langchain_huggingface import HuggingFaceEndpointEmbeddings
        if not model:
            model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        return HuggingFaceEndpointEmbeddings(model=model, task="feature-extraction")

    raise ValueError(f"'{provider}' no soportado como proveedor de embeddings. ")


class KnowledgeBase:

    def __init__(self, documents: List[str] | Path, embeddings: Any):
        """
        Vectoriza los documentos y los guarda en memoria.

        Args:
            documents: lista de textos o Path de un archivo de texto. Los documentos van separados por una línea en blanco.
            embeddings: modelo de get_embeddings_model.

        Raises:
            ValueError: si el archivo no existe o no hay ningún documento.
        """
        leidos = []

        if isinstance(documents, Path):
            if not documents.is_file():
                raise ValueError(f"El archivo '{documents}' no existe.")

            texto = documents.read_text(encoding="utf-8")

            for documento in texto.split("\n\n"):
                leidos.append(documento.strip())

        elif isinstance(documents, list):
            for documento in documents:
                leidos.append(str(documento))

        else:
            raise ValueError(f"documents tiene que ser una List[str] o el Path del archivo del que leerlos y se ha pasado un {type(documents).__name__}.")

        # Almcenamos los documentos no vacíos
        self._documents = []
        for documento in leidos:
            if documento:
                self._documents.append(documento)

        if not self._documents:
            raise ValueError("No se han pasado documents al tratar de inicializar la KnowledgeBase.")

        self._embeddings = embeddings
        self._vector_store = InMemoryVectorStore(self._embeddings)
        self._vector_store.add_texts(self._documents)

    def search(self, query: str, top_k: int = 3) -> str:
        """
        Devuelve los top_k documentos más parecidos a query separados por una línea en blanco.
        """
        encontrados = self._vector_store.similarity_search(query, k=top_k)

        texto = []
        for documento in encontrados:
            texto.append(documento.page_content)

        return "\n\n".join(texto)