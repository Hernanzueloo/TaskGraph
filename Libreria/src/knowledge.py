"""
En este archivo se define la clase KnowledgeBase que se basa en RAG para darle a los LLMs conocimiento para atender las solicitudes del usuario.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List

from langchain_core.vectorstores import InMemoryVectorStore


class KnowledgeBase: # TODO hacer que se pueda leer la base de datos de un archivo de texto
    """
    Base de conocimiento.
    """

    def __init__(self, documents: List[str], embeddings: Any):
        """
        Vectoriza y los almacena los documentos.

        Args:
            documents (List[str]): cadenas de texto que componen la base de conocimiento.
            embeddings: modelo para vectorizar los documentos.

        Raises:
            ValueError: si no se pasa ningún documento.
        """
        self._documents = [str(doc) for doc in documents]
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