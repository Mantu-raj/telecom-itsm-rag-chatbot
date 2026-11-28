"""
RAG Engine for Telecom ITSM Chatbot:
- Chunks the hardcoded 3-page document with page metadata
- Embeds chunks using OpenAI text-embedding-3-small
- Indexes embeddings in FAISS (IndexFlatIP for cosine similarity)
- Generates grounded answers using DeepSeek deepseek-chat
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

import faiss
import numpy as np
from openai import OpenAI

from document_data import TELECOM_ITSM_PAGES

EMBEDDING_MODEL = "text-embedding-3-small"
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

SYSTEM_PROMPT = """You are a precise, helpful Telecom ITSM (IT Service Management) assistant for NexaTel Communications.

CRITICAL GROUNDING RULES:
1. Answer the user's question ONLY using the provided Context Excerpts from the NexaTel Telecom ITSM SOP document.
2. Do NOT use outside knowledge, assumptions, or general telecom/ITIL facts that are not explicitly stated in the provided Context Excerpts.
3. Always cite the page number(s) and section(s) from the context (e.g., "[Page 1, Section 1.2]") to support your answer so the user can verify it.
4. If the provided context does not contain enough information to answer the question (or only partially answers it), clearly state: "The provided document does not contain information about this." and explain what is missing.
5. Be concise, structured (use bullet points or tables when appropriate), and accurate with all numbers, SLAs, timelines, and thresholds."""


@dataclass
class DocumentChunk:
    chunk_id: int
    page: int
    page_title: str
    section: str
    text: str


def chunk_document_pages(
    max_chars: int = 900,
    overlap_chars: int = 150,
) -> List[DocumentChunk]:
    """
    Split the 3-page Telecom ITSM document into semantically meaningful chunks
    while preserving page number and section title metadata.
    """
    chunks: List[DocumentChunk] = []
    chunk_id = 0

    for page_obj in TELECOM_ITSM_PAGES:
        page_num = page_obj["page"]
        page_title = page_obj["title"]
        content = page_obj["content"].strip()

        # Split by markdown section headings (### ...)
        sections = re.split(r"(?=^###\s+)", content, flags=re.MULTILINE)

        for raw_section in sections:
            section_text = raw_section.strip()
            if not section_text:
                continue

            # Extract section heading if present
            first_line = section_text.splitlines()[0].strip()
            section_name = (
                first_line.lstrip("#").strip()
                if first_line.startswith("#")
                else page_title
            )

            if len(section_text) <= max_chars:
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        page=page_num,
                        page_title=page_title,
                        section=section_name,
                        text=section_text,
                    )
                )
                chunk_id += 1
            else:
                # Split longer sections on paragraph boundaries with overlap
                paragraphs = [p.strip() for p in section_text.split("\n\n") if p.strip()]
                current = ""
                for para in paragraphs:
                    if current and len(current) + len(para) + 2 > max_chars:
                        chunks.append(
                            DocumentChunk(
                                chunk_id=chunk_id,
                                page=page_num,
                                page_title=page_title,
                                section=section_name,
                                text=current.strip(),
                            )
                        )
                        chunk_id += 1
                        tail = current[-overlap_chars:] if overlap_chars > 0 else ""
                        current = f"{tail}\n\n{para}" if tail else para
                    else:
                        current = f"{current}\n\n{para}" if current else para

                if current.strip():
                    chunks.append(
                        DocumentChunk(
                            chunk_id=chunk_id,
                            page=page_num,
                            page_title=page_title,
                            section=section_name,
                            text=current.strip(),
                        )
                    )
                    chunk_id += 1

    return chunks


def _normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize embeddings so inner product equals cosine similarity."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (vectors / norms).astype("float32")


def embed_texts(texts: List[str], openai_api_key: str) -> np.ndarray:
    """Generate embeddings using OpenAI text-embedding-3-small."""
    client = OpenAI(api_key=openai_api_key)
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )
    vectors = np.array([item.embedding for item in response.data], dtype="float32")
    return _normalize_vectors(vectors)


class TelecomFAISSIndex:
    """In-memory FAISS vector index over the hardcoded 3-page Telecom ITSM document."""

    def __init__(self, openai_api_key: str):
        self.chunks: List[DocumentChunk] = chunk_document_pages()
        texts = [c.text for c in self.chunks]
        embeddings = embed_texts(texts, openai_api_key)
        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)

    def search(
        self, query: str, openai_api_key: str, top_k: int = 4
    ) -> List[Tuple[DocumentChunk, float]]:
        """Retrieve top_k most similar chunks with cosine similarity scores."""
        query_vec = embed_texts([query], openai_api_key)
        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(query_vec, k)

        results: List[Tuple[DocumentChunk, float]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx != -1:
                results.append((self.chunks[int(idx)], float(score)))
        return results


def generate_grounded_answer(
    query: str,
    retrieved_chunks: List[Tuple[DocumentChunk, float]],
    deepseek_api_key: str,
    temperature: float = 0.1,
) -> str:
    """Call DeepSeek deepseek-chat using only the retrieved FAISS context."""
    context_blocks = []
    for chunk, score in retrieved_chunks:
        context_blocks.append(
            f"[Source: Page {chunk.page} | Section: {chunk.section} | Similarity: {score:.3f}]\n"
            f"{chunk.text}"
        )

    formatted_context = "\n\n" + ("\n\n" + "=" * 60 + "\n\n").join(context_blocks)

    user_message = (
        f"Context Excerpts from NexaTel Telecom ITSM SOP:\n"
        f"{formatted_context}\n\n"
        f"User Question: {query}\n\n"
        f"Answer strictly based on the Context Excerpts above and cite the page/section."
    )

    client = OpenAI(
        api_key=deepseek_api_key,
        base_url=DEEPSEEK_BASE_URL,
    )
    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=temperature,
        max_tokens=1024,
    )
    return response.choices[0].message.content or ""
