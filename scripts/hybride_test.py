#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jun 19 13:57:58 2026

@author: mac1
"""

"""hybride_test.py — prototype BM25 + RRF (jetable, on validera avant de greffer)."""
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).parent.parent
CHROMA_DIR = ROOT / "chroma_db"
MODEL_NAME = "sujet-ai/Marsilia-Embeddings-FR-Base"

MODEL_CACHE_CANDIDATES = [
    ROOT / "models_cache",
    ROOT.parent / "rag-finance" / "models_cache",
    ROOT.parent / "rag_lici" / "models_cache",
]
def get_model_cache():
    for p in MODEL_CACHE_CANDIDATES:
        if p.exists():
            return str(p)
    return None

client = chromadb.PersistentClient(path=str(CHROMA_DIR))
collection = client.get_collection("droit_locatif_v1")

# --- PAS 1 : récupérer tout le corpus ---
all_data = collection.get(include=["documents", "metadatas"])
all_ids   = all_data["ids"]
all_docs  = all_data["documents"]
all_metas = all_data["metadatas"]

print("Nombre de chunks récupérés :", len(all_ids))

from rank_bm25 import BM25Okapi
import re

def tokenize(texte):
    return re.findall(r"\w+", texte.lower())

# On tokenise les 175 chunks, puis on construit l'index BM25 dessus
corpus_tokens = [tokenize(d) for d in all_docs]
bm25 = BM25Okapi(corpus_tokens)

print("Index BM25 construit sur", len(corpus_tokens), "chunks.")
print("Exemple de tokens du chunk 0 :", corpus_tokens[0][:12])

question = "trêve hivernale expulsion"
q_tokens = tokenize(question)

scores = bm25.get_scores(q_tokens)
ordre_bm25 = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

print(f"\nBM25 — top 5 pour : {question!r}")
for rang, i in enumerate(ordre_bm25[:5], 1):
    print(f"  [{rang}] score {float(scores[i]):.2f} — {all_metas[i].get('titre', '?')}")
    
model = SentenceTransformer(MODEL_NAME, cache_folder=get_model_cache())
q_emb = model.encode([question]).tolist()
res = collection.query(
    query_embeddings=q_emb,
    n_results=len(all_ids),          # on classe TOUT le corpus
    include=["metadatas"],
)
ids_sem  = res["ids"][0]                       # ids classés par la sémantique
ids_bm25 = [all_ids[i] for i in ordre_bm25]    # ids classés par BM25

print("\nSémantique — top 5 :")
for rang, cid in enumerate(ids_sem[:5], 1):
    print(f"  [{rang}] {cid}")
print("BM25 — top 5 (ids) :")
for rang, cid in enumerate(ids_bm25[:5], 1):
    print(f"  [{rang}] {cid}")
    
def rrf(listes_ids, k=60):
    scores = {}
    for ids in listes_ids:                       # pour chaque liste (sém, bm25)
        for rang, cid in enumerate(ids, 1):      # rang commence à 1
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rang)
    return sorted(scores, key=lambda c: scores[c], reverse=True)

ids_fusion = rrf([ids_sem, ids_bm25])

print("\nRRF — top 5 fusionné :")
for rang, cid in enumerate(ids_fusion[:5], 1):
    print(f"  [{rang}] {cid}")