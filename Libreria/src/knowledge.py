"""
En este archivo se define la clase KnowledgeBase que se basa en RAG para darle a los LLMs conocimiento para atender las solicitudes del usuario.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List

from langchain_core.vectorstores import InMemoryVectorStore

def get_embeddings_model(provider: str = "openai", model: str = "") -> Any:
    """
    Devuelve el modelo de embeddings indicado para la KnowledgeBase.
    Si se usa openai o huggingface hay que tener la API Key guardada en la variable de entorno adecuada.

    Args:
        provider (str): nombre del proveedor (soportados openai, local y huggingface).
        model (str): nombre del modelo de embeddings (hay uno por defecto).

    Returns:
        Any: modelo de embeddings inicializado.

    Raises:
        ValueError: si el proveedor no está soportado.
    """
    provider = provider.lower()
    if provider == "openai": # Se saca la API Key de la variable de entorno OPENAI_API_KEY
        from langchain_openai import OpenAIEmbeddings
        if not model:
            model = "text-embedding-3-small"
        return OpenAIEmbeddings(model=model)
    
    elif provider == "local": # Se calculan en local y no necesita API Key
        from langchain_community.embeddings import FastEmbedEmbeddings
        if not model:
            model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        return FastEmbedEmbeddings(model_name=model)
    
    elif provider == "huggingface": # Se saca la API Key de la variable de entorno HUGGINGFACEHUB_API_TOKEN
        from langchain_huggingface import HuggingFaceEndpointEmbeddings
        if not model:
            model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        return HuggingFaceEndpointEmbeddings(model=model, task="feature-extraction")

    raise ValueError(f"'{provider}' no soportado como proveedor de embeddings. ")


class KnowledgeBase:
    """
    Base de conocimiento.
    """

    def __init__(self, documents: List[str] | Path, embeddings: Any):
        """
        Vectoriza y los almacena los documentos.

        Args:
            documents (List[str] | Path): cadenas de texto que componen la base de conocimiento o Path del archivo de texto en el que está almacenada.
            embeddings: modelo para vectorizar los documentos.

        Raises:
            ValueError: si hay algún error con los parámetros.
        """
        leidos = []

        if isinstance(documents, Path):  # Si se pasa el Path de un archivo
            if not documents.is_file():
                raise ValueError(f"El archivo '{documents}' no existe.")

            texto = documents.read_text(encoding="utf-8")

            for documento in texto.split("\n\n"): # Separamos cada párrafo del documento
                leidos.append(documento.strip())

        elif isinstance(documents, list): # Si se pasa una lista de cadenas de texto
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
        self._vector_store = InMemoryVectorStore(self._embeddings) # Guarda los documentos vectorizados en memoria
        self._vector_store.add_texts(self._documents)

    def search(self, query: str, top_k: int = 3) -> str:
        """
        Devuelve una cadena de texto con los documentos que más se parecen a la consulta.

        Args:
            query (str): consulta con la que se comparan los documentos.
            top_k (int): número de documentos de la KnowledgeBase que se quieren recuperar.

        Returns:
            str: Texto con los documentos que más se parecen a la consulta (ordenados de más parecido a menos).
        """
        encontrados = self._vector_store.similarity_search(query, k=top_k)  # Es de tipo list[Document]

        texto = []
        for documento in encontrados:
            texto.append(documento.page_content)

        return "\n\n".join(texto)