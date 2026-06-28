"""
eval_rerank.py — Mesure de l'apport du RERANKING (cross-encoder) sur la recherche
================================================================================
But : MESURER, pas supposer (réflexe anti-bricolage). On compare, sur le MÊME
panier de candidats, l'ordre donné par la recherche seule (bi-encodeur Marsilia)
à l'ordre après re-classement par un cross-encoder FR.

POURQUOI un panier plus profond que l'éval de base :
    Un reranker ne réordonne QUE le panier qu'on lui donne. Si on ne lui passe
    que le top-4, il ne peut jamais récupérer un alinéa-or absent du top-4
    (cas Q2 le 2026-06-13). On récupère donc un panier PROFOND (--pool, défaut 10),
    on mesure le rang de l'alinéa-or AVANT (ordre bi-encodeur) et APRÈS rerank,
    sur ce même panier. La comparaison isole l'effet du seul reranking.

CE QU'ON LIT :
    - "présent dans le panier (pool)" : borne haute de ce que le rerank peut faire.
    - rang-1 et rang moyen AVANT -> APRÈS : le gain (ou la perte) du reranking.
    - proximité (1 - distance) = score bi-encodeur (recherche). Le cross-encoder
      sort un score brut (logit), pas une proximité 0-1 : on l'affiche à part,
      sans le confondre avec la proximité.

LA MATIÈRE JURIDIQUE N'EST PAS ICI. Le jeu d'éval (questions, réponse-or, mots-clés
de l'alinéa-or) est IMPORTÉ de eval_locatif.py : une seule source de vérité.

Usage (sur le Mac, env conda ia_projects, APRÈS build_index.py) :
    conda activate ia_projects
    python eval/eval_rerank.py
    python eval/eval_rerank.py --pool 15 -k 4
    python eval/eval_rerank.py --collection droit_locatif_v1
"""

import argparse
import datetime
import sys
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder

# --- On réutilise TOUT le jeu d'éval et les réglages de l'éval de base ---
#     (même collection, même modèle d'embedding, même détection d'alinéa-or)
from eval_locatif import (
    JEU_EVAL,
    chunk_est_alinea_or,
    get_model_cache,
    MODEL_NAME,
    CHROMA_DIR,
)

ROOT = Path(__file__).parent.parent
RERANK_MODEL_DEFAUT = "antoinelouis/crossencoder-camembert-base-mmarcoFR"

# Recherche hybride (BM25+RRF) — module dans scripts/
sys.path.insert(0, str(ROOT / "scripts"))
from hybride import preparer_hybride, recherche_hybride


# ===========================================================================
# MESURE : rang de l'alinéa-or AVANT (bi-encodeur) et APRÈS (cross-encoder)
# ===========================================================================

def rang_alinea_or(docs, motifs):
    """Renvoie le rang 1-based du 1er chunk reconnu comme alinéa-or, ou None."""
    for rang, texte in enumerate(docs, 1):
        if chunk_est_alinea_or(texte, motifs):
            return rang
    return None


def mesurer_rerank(embed_model, reranker, collection, pool, hybride=False, prep=None):
    resultats = []
    for cas in JEU_EVAL:
        q = cas["question"]
        if hybride:
            # panier fusionné BM25 + sémantique (RRF), même format (docs, dists)
            docs, dists = recherche_hybride(q, embed_model, collection, prep, pool)
        else:
            q_emb = embed_model.encode([q]).tolist()
            res = collection.query(
                query_embeddings=q_emb,
                n_results=pool,
                include=["documents", "distances"],
            )
            docs = res["documents"][0]
            dists = res["distances"][0]

        # --- AVANT : ordre bi-encodeur (la recherche seule) ---
        rang_avant = rang_alinea_or(docs, cas["alinea_or_motifs"])
        prox_or = None
        if rang_avant is not None:
            prox_or = 1 - dists[rang_avant - 1]

        # --- RERANK : le cross-encoder note chaque paire (question, passage) ---
        paires = [[q, d] for d in docs]
        scores = reranker.predict(paires)  # np.array de logits
        ordre = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)
        docs_apres = [docs[i] for i in ordre]

        # --- APRÈS : rang de l'alinéa-or dans l'ordre re-classé ---
        rang_apres = rang_alinea_or(docs_apres, cas["alinea_or_motifs"])
        score_or = None
        if rang_apres is not None:
            # score reranker du chunk alinéa-or (le 1er reconnu dans l'ordre re-classé)
            for i in ordre:
                if chunk_est_alinea_or(docs[i], cas["alinea_or_motifs"]):
                    score_or = float(scores[i])
                    break

        resultats.append({
            "id": cas["id"],
            "question": q,
            "rang_avant": rang_avant,
            "rang_apres": rang_apres,
            "prox_or": prox_or,
            "score_or": score_or,
            "top1_avant": (docs[0][:110].replace("\n", " ") + "…") if docs else "(rien)",
            "top1_apres": (docs_apres[0][:110].replace("\n", " ") + "…") if docs_apres else "(rien)",
            "note": cas.get("note", ""),
        })
    return resultats


def _stats(resultats, cle_rang):
    n = len(resultats)
    trouves = [r for r in resultats if r[cle_rang] is not None]
    rang1 = [r for r in trouves if r[cle_rang] == 1]
    rang_moy = (sum(r[cle_rang] for r in trouves) / len(trouves)) if trouves else None
    return n, len(trouves), len(rang1), rang_moy


def afficher(resultats, pool):
    print("\n" + "=" * 76)
    print(f"  RERANKING MESURÉ — cross-encoder sur un panier profond (pool={pool})")
    print("=" * 76)
    for r in resultats:
        av = "ABSENT" if r["rang_avant"] is None else f"rang {r['rang_avant']}"
        ap = "ABSENT" if r["rang_apres"] is None else f"rang {r['rang_apres']}"
        prox = "—" if r["prox_or"] is None else f"{r['prox_or']:.2f}"
        sc = "—" if r["score_or"] is None else f"{r['score_or']:.2f}"
        print(f"\n[{r['id']}] {r['question']}")
        print(f"     alinéa-or  AVANT (bi-encodeur) : {av}   |   proximité : {prox}")
        print(f"     alinéa-or  APRÈS (reranker)    : {ap}   |   score rerank : {sc}")
        print(f"     top-1 avant : {r['top1_avant']}")
        print(f"     top-1 après : {r['top1_apres']}")
        if r["note"]:
            print(f"     ↳ {r['note']}")

    n, pres_av, r1_av, rm_av = _stats(resultats, "rang_avant")
    _, pres_ap, r1_ap, rm_ap = _stats(resultats, "rang_apres")
    sav = lambda x: "—" if x is None else f"{x:.2f}"

    print("\n" + "-" * 76)
    print("  BILAN — AVANT (recherche seule)  ->  APRÈS (reranking)")
    print("-" * 76)
    print(f"  Alinéa-or présent dans le panier : {pres_av}/{n}   (borne haute du rerank)")
    print(f"  Alinéa-or en rang 1   : {r1_av}/{n}  ->  {r1_ap}/{n}")
    print(f"  Rang moyen alinéa-or  : {sav(rm_av)}  ->  {sav(rm_ap)}   (1 = parfait)")
    print("-" * 76)
    print("  Lecture : si rang-1 monte et rang moyen baisse APRÈS, le reranking")
    print("  aide — à confronter à eval/resultats/eval_2026-06-13.md (top_k=4,")
    print("  recherche seule : présent 4/5, rang 1 = 1/5, rang moyen 2,00).")


def exporter(resultats, pool, collection_name, rerank_model, hybride=False):
    n, pres_av, r1_av, rm_av = _stats(resultats, "rang_avant")
    _, pres_ap, r1_ap, rm_ap = _stats(resultats, "rang_apres")
    sav = lambda x: "—" if x is None else f"{x:.2f}"

    date_jour = datetime.date.today().isoformat()
    horod = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    dossier = ROOT / "eval" / "resultats"
    dossier.mkdir(parents=True, exist_ok=True)
    suffixe = "_hybrid" if hybride else ""
    chemin = dossier / f"eval_rerank{suffixe}_{date_jour}.md"

    L = []
    L.append(f"# Reranking mesuré — RAG droit locatif — {horod}")
    L.append("")
    L.append(f"- Collection : `{collection_name}`")
    L.append(f"- Mode recherche : **{'HYBRIDE BM25+RRF' if hybride else 'sémantique seule'}**")
    L.append(f"- Modèle de reranking : `{rerank_model}`")
    L.append(f"- Profondeur du panier (pool) : {pool}")
    L.append("- Comparaison AVANT (bi-encodeur Marsilia) -> APRÈS (cross-encoder), même panier.")
    L.append("")
    L.append("## Bilan agrégé")
    L.append("")
    L.append(f"- Alinéa-or présent dans le panier : **{pres_av}/{n}** (borne haute du rerank)")
    L.append(f"- Alinéa-or en rang 1 : **{r1_av}/{n} -> {r1_ap}/{n}**")
    L.append(f"- Rang moyen de l'alinéa-or : **{sav(rm_av)} -> {sav(rm_ap)}** (1 = parfait)")
    L.append("")
    L.append("## Détail par question")
    L.append("")
    L.append("| ID | Rang AVANT | Rang APRÈS | Proximité (bi-enc.) | Score rerank |")
    L.append("|----|-----------|-----------|---------------------|--------------|")
    for r in resultats:
        av = "ABSENT" if r["rang_avant"] is None else str(r["rang_avant"])
        ap = "ABSENT" if r["rang_apres"] is None else str(r["rang_apres"])
        prox = "—" if r["prox_or"] is None else f"{r['prox_or']:.2f}"
        sc = "—" if r["score_or"] is None else f"{r['score_or']:.2f}"
        L.append(f"| {r['id']} | {av} | {ap} | {prox} | {sc} |")
    L.append("")
    L.append("> Référence recherche seule (top_k=4, 2026-06-13) : présent 4/5,")
    L.append("> rang 1 = 1/5, rang moyen 2,00, proximité 0,61.")
    L.append("> Rappel (session 7) : les jauges sont aveugles à l'incomplétude du")
    L.append("> corpus ; la réponse-or (juriste) reste l'œil sur le trou.")
    L.append("")
    chemin.write_text("\n".join(L), encoding="utf-8")
    return chemin


def main():
    parser = argparse.ArgumentParser(
        description="Mesure l'apport du reranking (cross-encoder) sur la recherche."
    )
    parser.add_argument("--pool", type=int, default=10,
                        help="Profondeur du panier de candidats à re-classer (défaut 10).")
    parser.add_argument("-k", "--top-k", type=int, default=4,
                        help="(réservé affichage) profondeur finale d'intérêt (défaut 4).")
    parser.add_argument("--collection", default="droit_locatif_v1")
    parser.add_argument("--rerank-model", default=RERANK_MODEL_DEFAUT)
    parser.add_argument("--hybrid", action="store_true",
                        help="Recherche hybride BM25+sémantique (RRF) avant rerank.")
    parser.add_argument("--no-export", action="store_true",
                        help="ne pas écrire le fichier de résultats horodaté.")
    args = parser.parse_args()

    embed_model = SentenceTransformer(MODEL_NAME, cache_folder=get_model_cache())
    reranker = CrossEncoder(args.rerank_model)

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        collection = client.get_collection(args.collection)
    except Exception:
        print(f"ERREUR : collection '{args.collection}' introuvable.")
        print("→ Lance d'abord : python scripts/build_index.py")
        return

    prep = preparer_hybride(collection) if args.hybrid else None
    resultats = mesurer_rerank(embed_model, reranker, collection, args.pool,
                               hybride=args.hybrid, prep=prep)
    afficher(resultats, args.pool)
    if args.hybrid:
        print("\n>>> Mode HYBRIDE (BM25+RRF) actif <<<")

    if not args.no_export:
        chemin = exporter(resultats, args.pool, args.collection,
                          args.rerank_model, hybride=args.hybrid)
        print(f"\nRésultats archivés : {chemin}")

    print("\n(Rappel : le reranker ne réordonne que le panier ; un alinéa-or absent")
    print(" du panier ne peut PAS être récupéré. Augmente --pool si besoin de recall.)")


if __name__ == "__main__":
    main()
