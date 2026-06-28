"""
etat_corpus.py — où en est la collecte du corpus ?
==================================================
Lit le manifeste (corpus_droit_locatif/corpus_manifest.json) et regarde quels
textes sont DÉJÀ présents dans corpus_droit_locatif/raw/. Affiche un tableau
« fait / à faire » + signale les incohérences (manifeste dit collecté mais
fichier absent, ou l'inverse). Aucun modèle, aucune dépendance lourde.

Usage (n'importe où, mais depuis la racine du projet de préférence) :
    python scripts/etat_corpus.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
MANIFESTE = ROOT / "corpus_droit_locatif" / "corpus_manifest.json"
RAW_DIR = ROOT / "corpus_droit_locatif" / "raw"


def main():
    if not MANIFESTE.is_file():
        print(f"ERREUR : manifeste introuvable : {MANIFESTE}")
        return
    data = json.loads(MANIFESTE.read_text(encoding="utf-8"))
    textes = data.get("textes", [])

    print("=" * 78)
    print(f"  ÉTAT DU CORPUS — {data.get('produit', '?')}")
    print(f"  Manifeste du {data.get('date_manifeste', '?')} | collection : "
          f"{data.get('collection_cible', '?')}")
    print("=" * 78)
    print(f"  {'prio':<4} {'id':<22} {'raw/':<6} {'statut manifeste':<14} incohérence")
    print("  " + "-" * 74)

    n_present = 0
    incoherences = []
    for t in sorted(textes, key=lambda x: (x.get("priorite", 99), x.get("id", ""))):
        tid = t.get("id", "?")
        present = (RAW_DIR / f"{tid}.json").is_file()
        if present:
            n_present += 1
        statut = t.get("statut", "?")
        flag = ""
        if present and statut == "à collecter":
            flag = "fichier présent mais statut 'à collecter'"
        elif not present and statut == "collecté":
            flag = "statut 'collecté' mais fichier ABSENT"
        if flag:
            incoherences.append((tid, flag))
        print(f"  {t.get('priorite','?'):<4} {tid:<22} "
              f"{'oui' if present else 'non':<6} {statut:<14} {flag}")

    print("  " + "-" * 74)
    print(f"  Présents dans raw/ : {n_present}/{len(textes)}")
    a_faire = [t['id'] for t in sorted(textes, key=lambda x: x.get('priorite', 99))
               if not (RAW_DIR / f"{t['id']}.json").is_file()]
    if a_faire:
        print(f"  À collecter (ordre de priorité) : {', '.join(a_faire)}")
    else:
        print("  Tout le manifeste est collecté. → python scripts/build_index.py")
    if incoherences:
        print("\n  ⚠ Incohérences à régler (mets à jour le champ 'statut' du manifeste) :")
        for tid, flag in incoherences:
            print(f"    - {tid} : {flag}")
    print("=" * 78)


if __name__ == "__main__":
    main()
