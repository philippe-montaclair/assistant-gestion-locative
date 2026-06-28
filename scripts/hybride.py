#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jun 19 16:23:52 2026

@author: mac1
"""
"""hybride.py — recherche BM25 + sémantique fusionnées par RRF (levier de recall)."""
import re
from rank_bm25 import BM25Okapi

def tokenize(texte):
    return re.findall(r"\w+", texte.lower())

def preparer_hybride(collection):
    """Construit l'index BM25 sur TOUT le corpus, UNE fois (réutilisé sur les 22 Q)."""
    data = collection.get(include=["documents", "metadatas"])
    all_ids  = data["ids"]
    all_docs = data["documents"]
    bm25 = BM25Okapi([tokenize(d) for d in all_docs])
    return bm25, all_ids, all_docs

def rrf(listes_ids, k=60):
    scores = {}
    for ids in listes_ids:
        for rang, cid in enumerate(ids, 1):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rang)
    return sorted(scores, key=lambda c: scores[c], reverse=True)

def recherche_hybride(question, embed_model, collection, prep, pool, k=60):
    bm25, all_ids, all_docs = prep
    # 1) sémantique sur TOUT le corpus -> on en tire une carte id -> (texte, distance)
    q_emb = embed_model.encode([question]).tolist()
    res = collection.query(query_embeddings=q_emb, n_results=len(all_ids),
                           include=["documents", "distances"])
    ids_sem = res["ids"][0]
    texte_par_id = {cid: t for cid, t in zip(ids_sem, res["documents"][0])}
    dist_par_id  = {cid: d for cid, d in zip(ids_sem, res["distances"][0])}
    # 2) BM25 sur TOUT le corpus
    scores = bm25.get_scores(tokenize(question))
    ids_bm25 = [all_ids[i] for i in sorted(range(len(scores)),
                                           key=lambda i: scores[i], reverse=True)]
    # 3) fusion RRF -> on garde les `pool` premiers, au format (docs, dists)
    ids_fusion = rrf([ids_sem, ids_bm25], k=k)[:pool]
    docs  = [texte_par_id[cid] for cid in ids_fusion]
    dists = [dist_par_id[cid]  for cid in ids_fusion]
    return docs, dists
