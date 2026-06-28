"""
texte_vers_corpus.py — fabrique un fichier de corpus depuis un texte brut
=========================================================================
Tu n'écris JAMAIS de JSON à la main. Tu colles le texte d'un article de loi
(copié depuis Legifrance) dans un fichier .txt, et ce script en fait un JSON
propre dans corpus_droit_locatif/raw/, prêt à être indexé.

Procédure :
1. Sur Legifrance, copie le texte de l'article (rien que le texte juridique).
2. Colle-le dans un fichier texte, par exemple :
       corpus_droit_locatif/sources_txt/loi_89-462_art15.txt
3. Lance (sur ton Mac, env ia_projects) :
       python scripts/texte_vers_corpus.py \
           corpus_droit_locatif/sources_txt/loi_89-462_art15.txt \
           --id loi_89-462_art15 \
           --titre "Loi n° 89-462 - Article 15 (congé du bailleur)" \
           --type loi \
           --annee 1989 \
           --url "https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000042193498/"
4. Recommence pour chaque texte, puis : python scripts/build_index.py

Le but : la LOI vient de toi (juriste), vérifiée à la source. Le script ne fait
que mettre en forme. Aucune invention de contenu.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "corpus_droit_locatif" / "raw"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fichier_txt", help="Chemin du .txt contenant le texte collé.")
    parser.add_argument("--id", required=True, help="Identifiant court et unique, ex. loi_89-462_art15")
    parser.add_argument("--titre", required=True, help="Titre lisible du document.")
    parser.add_argument("--type", default="loi",
                        choices=["loi", "decret", "code", "jurisprudence", "autre"])
    parser.add_argument("--source", default="Legifrance")
    parser.add_argument("--annee", default="")
    parser.add_argument("--url", default="")
    parser.add_argument("--legiarti", default="",
                        help="Identifiant LEGIARTI de la version retenue (traçabilité).")
    parser.add_argument("--date-vigueur", default="",
                        help="Date de début de vigueur de cette version (AAAA-MM-JJ).")
    parser.add_argument("--etat", default="VIGUEUR",
                        help="État de la version (par défaut VIGUEUR).")
    args = parser.parse_args()

    chemin = Path(args.fichier_txt)
    if not chemin.is_file():
        print(f"ERREUR : fichier introuvable : {chemin}")
        sys.exit(1)

    texte = chemin.read_text(encoding="utf-8").strip()
    if len(texte) < 30:
        print("ERREUR : le texte est vide ou trop court. As-tu bien collé l'article ?")
        sys.exit(1)

    doc = {
        "id": args.id,
        "titre": args.titre,
        "type_doc": args.type,
        "source": args.source,
        "annee": args.annee,
        "url": args.url,
        "version": {
            "legiarti": args.legiarti,
            "date_vigueur": args.date_vigueur,
            "etat": args.etat,
            "date_collecte": datetime.date.today().isoformat(),
        },
        "texte": texte,
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    sortie = RAW_DIR / f"{args.id}.json"
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)

    print(f"✓ Corpus écrit : {sortie}")
    print(f"  {len(texte.split())} mots. Type : {args.type}. Source : {args.source}.")
    print(f"  Version : {args.etat} | LEGIARTI {args.legiarti or '(non renseigné)'} | "
          f"vigueur {args.date_vigueur or '(non renseignée)'} | collecté le "
          f"{doc['version']['date_collecte']}")
    if not args.legiarti or not args.date_vigueur:
        print("  ⚠ Pense à renseigner --legiarti et --date-vigueur (traçabilité EN VIGUEUR).")
    print("  Quand tous tes textes sont là → python scripts/build_index.py")


if __name__ == "__main__":
    main()
