"""Choose the passages that matter for the commissioning date: chunk, embed, search, rerank.

1. Split each document into chunks of 300 characters with 40 characters of overlap, and
   keep the metadata: project, source, type and date.
2. Embed the chunks locally, so no document text leaves the machine for embedding. The
   grid operators write in German, so the default is a multilingual model. Chroma's
   default model (all-MiniLM-L6-v2) is English-only and is kept for comparison.
3. Search with several phrasings of the question, in English and German. The metadata
   filter keeps the project and, by default, only grid operator correspondence, because
   only that type can carry a commissioning date under the rules.
4. Rerank the candidates with a local multilingual cross-encoder, or with Cohere Rerank if
   COHERE_API_KEY is set. If no reranker can be used, the vector order is kept.
5. Return the whole documents behind the best chunks, sorted by date, because the rules
   check the quote against the full document.

The input is the redacted text from mvp/pii.py. The trace holds only IDs, never text.
"""
import logging
import os
import uuid
from functools import lru_cache

from langchain_text_splitters import RecursiveCharacterTextSplitter

log = logging.getLogger(__name__)

GRID = "grid operator correspondence"
CHUNK_SIZE, CHUNK_OVERLAP = 300, 40
QUERIES = [
    "When will the grid operator commission or connect the plant?",
    "commissioning date rescheduled, delayed or confirmed by the grid operator",
    "new connection or energisation slot for the site",
    "Wann erfolgt die Inbetriebnahme bzw. der Netzanschluss der Anlage?",
    "Inbetriebnahmetermin verschoben, bestätigt oder neu zugewiesen",
]
# The reranker scores each chunk against one English and one German question and keeps
# the higher score.
RERANK_QUERIES = [QUERIES[0], QUERIES[3]]

# All models run locally. Licence: Apache-2.0 (checked on Hugging Face on 2026-12-02).
EMBEDDINGS = {
    "multilingual": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "english": "all-MiniLM-L6-v2 (Chroma default, ONNX)",
}
CROSS_ENCODERS = {
    "cross-encoder": "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",  # multilingual
    "cross-encoder-en": "cross-encoder/ms-marco-MiniLM-L6-v2",  # English baseline
}
COHERE_MODEL = "rerank-v3.5"
RERANKERS = ("auto", "cohere", *CROSS_ENCODERS, "none")


def chunk_documents(project_id, documents, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    chunks = []
    for d in documents:
        for n, piece in enumerate(splitter.split_text(d["text"])):
            chunks.append({"id": f"{project_id}|{d['source_id']}#{n}", "text": piece,
                           "metadata": {"project_id": project_id, "source_id": d["source_id"],
                                        "type": d["type"], "date": d["date"]}})
    return chunks


@lru_cache(maxsize=None)
def embedding_function(name):
    from chromadb.utils import embedding_functions
    if name == "english":
        return embedding_functions.DefaultEmbeddingFunction()
    if name == "multilingual":
        return embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDINGS["multilingual"])
    raise ValueError(f"Unknown embedding model: {name}")


@lru_cache(maxsize=None)
def _cross_encoder(name):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(CROSS_ENCODERS[name])


def _cohere_scores(candidates):
    import cohere  # not installed by default
    client = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))
    scores = [0.0] * len(candidates)
    for query in RERANK_QUERIES:
        result = client.rerank(model=COHERE_MODEL, query=query,
                               documents=[c["text"] for c in candidates])
        for item in result.results:
            scores[item.index] = max(scores[item.index], float(item.relevance_score))
    return scores


def _cross_encoder_scores(name, candidates):
    model = _cross_encoder(name)
    per_query = [model.predict([(query, c["text"]) for c in candidates])
                 for query in RERANK_QUERIES]
    return [max(float(scores[i]) for scores in per_query) for i in range(len(candidates))]


def rerank(candidates, backend="auto"):
    """Return (candidates sorted by relevance, reranker used). "auto" uses Cohere if
    COHERE_API_KEY is set and the multilingual cross-encoder otherwise."""
    if backend not in RERANKERS:
        raise ValueError(f"Unknown reranker: {backend}")
    if not candidates or backend == "none":
        return candidates, "none"
    tries = []
    if backend in ("auto", "cohere") and os.getenv("COHERE_API_KEY"):
        tries.append("cohere")
    tries.append(backend if backend in CROSS_ENCODERS else "cross-encoder")
    for name in tries:
        try:
            scores = (_cohere_scores(candidates) if name == "cohere"
                      else _cross_encoder_scores(name, candidates))
        except Exception as error:  # the model cannot load or the service fails
            log.warning("Reranker unavailable: reranker=%s error=%s", name,
                        type(error).__name__)
            continue
        ranked = sorted(zip(candidates, scores), key=lambda pair: -pair[1])
        return [{**c, "rerank_score": s} for c, s in ranked], name
    return candidates, "none"


def search(project_id, documents, embedding="multilingual", source_type=GRID, k=8):
    """Search an in-memory Chroma index with all phrasings. Returns the candidate chunks,
    best first, each with its smallest cosine distance."""
    import chromadb

    chunks = chunk_documents(project_id, documents)
    # Telemetry off: nothing about the index leaves the machine.
    client = chromadb.EphemeralClient(
        settings=chromadb.config.Settings(anonymized_telemetry=False))
    collection = client.create_collection(
        f"pmo-{uuid.uuid4().hex}", embedding_function=embedding_function(embedding),
        metadata={"hnsw:space": "cosine"})
    try:
        if chunks:
            collection.add(ids=[c["id"] for c in chunks], documents=[c["text"] for c in chunks],
                           metadatas=[c["metadata"] for c in chunks])
        where = {"project_id": project_id}
        if source_type:
            where = {"$and": [where, {"type": source_type}]}
        available = sum(1 for c in chunks if c["metadata"]["project_id"] == project_id
                        and (not source_type or c["metadata"]["type"] == source_type))
        best = {}
        if available:
            result = collection.query(query_texts=QUERIES, n_results=min(k, available),
                                      where=where)
            for ids, texts, metas, distances in zip(result["ids"], result["documents"],
                                                    result["metadatas"], result["distances"]):
                for cid, text, meta, distance in zip(ids, texts, metas, distances):
                    if cid not in best or distance < best[cid]["distance"]:
                        best[cid] = {"id": cid, "text": text, "metadata": meta,
                                     "distance": float(distance)}
        return sorted(best.values(), key=lambda c: c["distance"])
    finally:
        client.delete_collection(collection.name)


def retrieve(project_id, documents, embedding="multilingual", reranker="auto",
             source_type=GRID, k=8, top_n=4):
    """Return (documents for the LLM sorted by date, trace with IDs only)."""
    candidates = search(project_id, documents, embedding, source_type, k)
    ranked, used = rerank(candidates, reranker)
    parents = []
    for c in ranked:
        if c["metadata"]["source_id"] not in parents:
            parents.append(c["metadata"]["source_id"])
        if len(parents) == top_n:
            break
    by_id = {d["source_id"]: d for d in documents}
    chosen = sorted((by_id[s] for s in parents), key=lambda d: d["date"])
    return chosen, {
        "applied": True, "embedding": EMBEDDINGS[embedding], "reranker": used,
        "source_filter": source_type or "none", "candidates": len(candidates),
        "ranked_sources": parents, "chosen_sources": [d["source_id"] for d in chosen]}
