"""
retrieve.py — RAG droit locatif : la RECHERCHE (le « savoir »)
=============================================================
Pose une question en langage courant. Le script encode la question avec le
même modèle que l'index, cherche les passages les plus proches dans ChromaDB,
puis (par défaut) les RE-CLASSE avec un cross-encoder, et affiche les extraits
AVEC leur source (titre + URL Legifrance).

C'est le cœur du RAG : on ne demande pas au modèle de SE SOUVENIR de la loi,
on va la CHERCHER dans le corpus, puis on cite la source. Pas d'invention.

DEUX ÉTAGES DE RECHERCHE :
  1. bi-encodeur (Marsilia)  : rapide, ramène un PANIER profond de candidats.
  2. cross-encoder (rerank)  : plus lent mais plus fin, RE-CLASSE ce panier et
     remonte le bon passage en tête. Mesuré utile en session 14 (rang moyen
     2,60 -> 1,20 ; rang-1 1/5 -> 4/5). Désactivable par --no-rerank.

Le reranker ne réordonne QUE le panier ramené : un passage absent du panier ne
peut pas être récupéré. D'où --pool (profondeur du panier avant rerank).

Usage (sur ton Mac, env conda ia_projects) :
    conda activate ia_projects
    python scripts/retrieve.py "quel préavis pour un congé pour vente ?"
    python scripts/retrieve.py "dépôt de garantie délai de restitution" -k 5
    python scripts/retrieve.py "révision du loyer" --no-rerank      # version rapide
    python scripts/retrieve.py "charges récupérables" --pool 15     # panier plus large
"""

import argparse
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder

ROOT = Path(__file__).parent.parent
CHROMA_DIR = ROOT / "chroma_db"
MODEL_CACHE_CANDIDATES = [
    ROOT / "models_cache",
    ROOT.parent / "rag-finance" / "models_cache",
    ROOT.parent / "rag_lici" / "models_cache",
]
MODEL_NAME = "sujet-ai/Marsilia-Embeddings-FR-Base"
# Reranker FR-natif (CamemBERT, mMARCO-fr). Mesuré en session 14.
RERANK_MODEL = "antoinelouis/crossencoder-camembert-base-mmarcoFR"


def get_model_cache():
    for p in MODEL_CACHE_CANDIDATES:
        if p.exists():
            return str(p)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="Question en langage courant.")
    parser.add_argument("-k", "--top-k", type=int, default=4,
                        help="Nombre d'extraits à AFFICHER au final (défaut 4).")
    parser.add_argument("--collection", default="droit_locatif_v1")
    parser.add_argument("--pool", type=int, default=10,
                        help="Profondeur du panier ramené avant rerank (défaut 10).")
    parser.add_argument("--no-rerank", action="store_true",
                        help="Désactive le reranking (version rapide, bi-encodeur seul).")
    parser.add_argument("--rerank-model", default=RERANK_MODEL,
                        help="Modèle de reranking (cross-encoder).")
    args = parser.parse_args()

    model = SentenceTransformer(MODEL_NAME, cache_folder=get_model_cache())
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        collection = client.get_collection(args.collection)
    except Exception:
        print(f"ERREUR : collection '{args.collection}' introuvable.")
        print("→ Lance d'abord : python scripts/build_index.py")
        return

    rerank_actif = not args.no_rerank
    # Si on rerank, on ramène un panier profond puis on re-classe ; sinon top_k direct.
    n_ramener = max(args.pool, args.top_k) if rerank_actif else args.top_k

    q_emb = model.encode([args.question]).tolist()
    res = collection.query(
        query_embeddings=q_emb,
        n_results=n_ramener,
        include=["documents", "metadatas", "distances"],
    )

    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]

    print(f"\nQuestion : {args.question}")
    print("=" * 70)
    if not docs:
        print("Aucun passage trouvé. Le corpus est-il indexé ?")
        return

    # --- RERANKING (par défaut) : re-classe le panier avec le cross-encoder ---
    scores_rerank = [None] * len(docs)
    if rerank_actif:
        reranker = CrossEncoder(args.rerank_model)
        paires = [[args.question, d] for d in docs]
        notes = reranker.predict(paires)  # logits ; plus haut = plus pertinent
        ordre = sorted(range(len(docs)), key=lambda i: notes[i], reverse=True)
        docs = [docs[i] for i in ordre]
        metas = [metas[i] for i in ordre]
        dists = [dists[i] for i in ordre]
        scores_rerank = [float(notes[i]) for i in ordre]

    # On n'affiche que les top_k meilleurs (après rerank si actif)
    docs = docs[:args.top_k]
    metas = metas[:args.top_k]
    dists = dists[:args.top_k]
    scores_rerank = scores_rerank[:args.top_k]

    mode = "bi-encodeur + reranking" if rerank_actif else "bi-encodeur seul (--no-rerank)"
    print(f"Mode de recherche : {mode}")

    for rang, (texte, meta, dist, sc) in enumerate(zip(docs, metas, dists, scores_rerank), 1):
        # distance cosinus -> score de proximité (1 = identique, 0 = sans rapport)
        proximite = 1 - dist
        ligne_score = f"proximité {proximite:.2f}"
        if sc is not None:
            ligne_score += f" | score rerank {sc:.2f}"
        print(f"\n[{rang}] {ligne_score} — {meta.get('titre', '?')}")
        print(f"    source : {meta.get('source', '?')} | {meta.get('url', '(sans URL)')}")
        if meta.get("date_vigueur") or meta.get("legiarti"):
            print(f"    version : {meta.get('etat', '?')} depuis "
                  f"{meta.get('date_vigueur', '?')} | LEGIARTI {meta.get('legiarti', '?')}")
        print("    " + "-" * 60)
        extrait = texte.strip()
        if len(extrait) > 600:
            extrait = extrait[:600] + " […]"
        for ligne in extrait.splitlines():
            print("    " + ligne)

    print("\n" + "=" * 70)
    print("Rappel : ces extraits sont la MATIÈRE PREMIÈRE. La rédaction finale")
    print("(lettre, réponse) doit citer la source et être validée par un humain.")


if __name__ == "__main__":
    main()
