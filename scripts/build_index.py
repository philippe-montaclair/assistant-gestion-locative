"""
build_index.py — RAG droit locatif
==================================
Lit les JSON de corpus_droit_locatif/raw/, découpe en chunks (par alinéa),
encode avec Marsilia-Embeddings-FR-Base (sentence-transformers) et stocke
dans ChromaDB local. C'est EXACTEMENT le moteur de rag-finance, pointé sur
le corpus du droit locatif.

Usage (sur ton Mac, env conda ia_projects) :
    conda activate ia_projects
    python scripts/build_index.py

Options :
    --max-mots   300            taille max d'un chunk (en mots)
    --overlap    30             recouvrement entre chunks (en mots)
    --collection droit_locatif_v1
"""

import argparse
import json
import re
import sys
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

# --- Chemins (tout est relatif à la racine du projet) ---
ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "corpus_droit_locatif" / "raw"
CHUNKS_DIR = ROOT / "corpus_droit_locatif" / "chunks"
CHROMA_DIR = ROOT / "chroma_db"

# On réutilise le modèle déjà téléchargé pour rag-finance (pas de re-téléchargement)
MODEL_CACHE_CANDIDATES = [
    ROOT / "models_cache",
    ROOT.parent / "rag-finance" / "models_cache",
    ROOT.parent / "rag_lici" / "models_cache",
    ROOT.parent / "rag_juridique" / "models_cache",
]
MODEL_NAME = "sujet-ai/Marsilia-Embeddings-FR-Base"


def get_model_cache():
    for p in MODEL_CACHE_CANDIDATES:
        if p.exists():
            return str(p)
    return None


def chunk_text(text, max_mots, overlap):
    """Découpe par double saut de ligne (alinéas), puis fenêtres glissantes
    si un alinéa dépasse max_mots."""
    paragraphes = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    chunks = []
    for para in paragraphes:
        mots = para.split()
        if len(mots) <= max_mots:
            chunks.append(para)
        else:
            debut = 0
            while debut < len(mots):
                fin = min(debut + max_mots, len(mots))
                chunks.append(" ".join(mots[debut:fin]))
                if fin == len(mots):
                    break
                debut += max_mots - overlap
    return [c for c in chunks if len(c.split()) >= 5]


def load_documents():
    """Chaque JSON de corpus_droit_locatif/raw/ a la structure produite par
    scripts/texte_vers_corpus.py :
    {
        "id": "loi_89-462_art15",
        "titre": "Loi n° 89-462 - Article 15",
        "type_doc": "loi|decret|code|jurisprudence|autre",
        "source": "Legifrance",
        "annee": "1989",
        "url": "https://www.legifrance.gouv.fr/...",
        "texte": "contenu brut de l'article"
    }
    """
    docs = []
    for filepath in sorted(RAW_DIR.glob("*.json")):
        if filepath.name.startswith("_"):
            continue  # fichiers d'essai/brouillon ignorés
        with open(filepath, encoding="utf-8") as f:
            docs.append(json.load(f))
    return docs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-mots", type=int, default=300)
    parser.add_argument("--overlap", type=int, default=30)
    parser.add_argument("--collection", type=str, default="droit_locatif_v1")
    args = parser.parse_args()

    print(f"Config : max_mots={args.max_mots}, overlap={args.overlap}, "
          f"collection='{args.collection}'")

    cache = get_model_cache()
    print(f"Cache modèle : {cache}" if cache
          else "Cache modèle non trouvé — téléchargement en cours…")
    model = SentenceTransformer(MODEL_NAME, cache_folder=cache)
    print(f"Modèle chargé : {MODEL_NAME}")

    docs = load_documents()
    if not docs:
        print(f"ERREUR : aucun JSON trouvé dans {RAW_DIR}")
        print("→ Lis corpus_droit_locatif/corpus_a_rassembler.md, puis utilise")
        print("  scripts/texte_vers_corpus.py pour fabriquer tes fichiers de corpus.")
        sys.exit(1)
    print(f"{len(docs)} documents chargés depuis {RAW_DIR}")

    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    all_chunks = []
    for doc in docs:
        for i, chunk in enumerate(chunk_text(doc["texte"], args.max_mots, args.overlap)):
            all_chunks.append({
                "id": f"{doc['id']}_chunk{i}",
                "texte": chunk,
                "metadata": {
                    "doc_id": doc["id"],
                    "titre": doc.get("titre", ""),
                    "type_doc": doc.get("type_doc", ""),
                    "source": doc.get("source", ""),
                    "annee": doc.get("annee", ""),
                    "url": doc.get("url", ""),
                    "legiarti": doc.get("version", {}).get("legiarti", ""),
                    "date_vigueur": doc.get("version", {}).get("date_vigueur", ""),
                    "etat": doc.get("version", {}).get("etat", ""),
                    "date_collecte": doc.get("version", {}).get("date_collecte", ""),
                    "chunk_index": i,
                    "nb_mots": len(chunk.split()),
                },
            })
    print(f"{len(all_chunks)} chunks créés (depuis {len(docs)} documents)")

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection(args.collection)
        print(f"Collection '{args.collection}' existante supprimée.")
    except Exception:
        pass
    collection = client.create_collection(
        name=args.collection, metadata={"hnsw:space": "cosine"}
    )

    textes = [c["texte"] for c in all_chunks]
    print("Embedding en cours…")
    embeddings = model.encode(textes, batch_size=64, show_progress_bar=True).tolist()
    collection.add(
        ids=[c["id"] for c in all_chunks],
        embeddings=embeddings,
        documents=textes,
        metadatas=[c["metadata"] for c in all_chunks],
    )

    print(f"\n✓ Index '{args.collection}' créé — {len(all_chunks)} chunks dans {CHROMA_DIR}")
    print("Prêt pour : python scripts/retrieve.py \"ta question de droit locatif\"")


if __name__ == "__main__":
    main()
