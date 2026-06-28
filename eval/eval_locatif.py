"""
eval_locatif.py — Mini-éval du RAG droit locatif (les 3 jauges du RAG Triad)
============================================================================
But : MESURER au lieu de juger à l'œil (réflexe anti-bricolage, session 12).

On reprend TEXTUELLEMENT les trois jauges classiques d'évaluation d'un RAG :

    1. CONTEXT RELEVANCE  (amont — le « bibliothécaire » : la RECHERCHE)
       Le passage ramené est-il le bon ? À quel rang ? avec quelle proximité ?
       -> MESURÉ DÈS MAINTENANT, avec retrieve seul, SANS Ollama.

    2. GROUNDEDNESS       (aval — le « lecteur » reste-t-il collé au texte)
       La réponse s'appuie-t-elle LITTÉRALEMENT sur le passage, sans inventer ?
       -> ACTIVÉ PLUS TARD (besoin du qwen3:8b qui génère + corpus enrichi).

    3. ANSWER RELEVANCE   (aval — le « lecteur » répond-il à la question)
       La réponse adresse-t-elle vraiment la question posée ?
       -> ACTIVÉ PLUS TARD (besoin du 8B).

GARDE-FOU CONNU (session 7) : les 3 jauges sont AVEUGLES à l'incomplétude.
Si la bonne info est ABSENTE du corpus, les 3 peuvent rester « vertes » sur une
réponse fausse. C'est pourquoi chaque question porte une RÉPONSE-OR écrite par le
juriste : elle seule voit le trou.

IMPORTANT — la loi ne vient PAS de ce fichier. Les réponses-or et les mots-clés
de détection de l'alinéa-or sont des CANDIDATS, à VÉRIFIER sur le texte réel
indexé (corpus_droit_locatif/sources_txt/loi_89-462_art15.txt, version en
vigueur). Si un alinéa-or n'est pas détecté, AJUSTE les mots-clés ci-dessous
pour qu'ils collent au texte réel — ne touche pas à la logique de mesure.

Usage (sur ton Mac, env conda ia_projects, APRÈS build_index.py) :
    conda activate ia_projects
    python eval/eval_locatif.py
    python eval/eval_locatif.py -k 5         # profondeur de recherche
    python eval/eval_locatif.py --collection droit_locatif_v1
"""

import argparse
import datetime
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

# --- Chemins : identiques à scripts/retrieve.py (même moteur, même index) ---
ROOT = Path(__file__).parent.parent
CHROMA_DIR = ROOT / "chroma_db"
MODEL_CACHE_CANDIDATES = [
    ROOT / "models_cache",
    ROOT.parent / "rag-finance" / "models_cache",
    ROOT.parent / "rag_lici" / "models_cache",
    ROOT.parent / "rag_juridique" / "models_cache",
]
MODEL_NAME = "sujet-ai/Marsilia-Embeddings-FR-Base"


# ===========================================================================
# LE JEU D'ÉVAL — la matière juridique vient du juriste, vérifiée à la source.
#
# Pour chaque question :
#   - "question"          : posée en langage courant (ce qu'on envoie au RAG).
#   - "reponse_or"        : la bonne réponse, écrite par toi (sert d'œil sur
#                           l'incomplétude ; utilisée plus tard pour l'aval).
#   - "alinea_or_motifs"  : comment RECONNAÎTRE l'alinéa-or parmi les chunks
#                           ramenés. C'est une liste de GROUPES de mots-clés :
#                           un chunk est l'alinéa-or s'il contient TOUS les mots
#                           d'AU MOINS UN groupe. (Ex. [["six mois","bailleur"]]
#                           = le chunk doit contenir « six mois » ET « bailleur ».)
#                           >>> AJUSTE ces mots-clés s'ils ne matchent pas le
#                               texte réel de l'art. 15 indexé. <<<
# ===========================================================================

JEU_EVAL = [
    {
        "id": "Q1",
        "question": "Quel délai de préavis le bailleur doit-il respecter pour donner congé d'un logement vide ?",
        "reponse_or": "6 mois (préavis du bailleur, logement vide).",
        "alinea_or_motifs": [["six mois", "bailleur"], ["6 mois", "bailleur"]],
        "note": "PIVOT : rejoue le piège « 4 mois » / distracteur « notice » mesuré en session 12.",
    },
    {
        "id": "Q2",
        "question": "Pour quels motifs le bailleur peut-il donner congé à l'échéance du bail ?",
        "reponse_or": "Reprise, vente, ou motif légitime et sérieux.",
        "alinea_or_motifs": [["légitime et sérieux"]],
        "note": "",
    },
    {
        "id": "Q3",
        "question": "En cas de congé pour vente, de quel droit le locataire bénéficie-t-il ?",
        "reponse_or": "Une priorité : le congé pour vente vaut offre de vente au profit du locataire (droit de préemption).",
        "alinea_or_motifs": [["offre de vente"], ["vente", "prioritaire"]],
        "note": "",
    },
    {
        "id": "Q4",
        "question": "Que doit indiquer la lettre de congé pour reprise ?",
        "reponse_or": "Le bénéficiaire de la reprise et son lien avec le bailleur.",
        "alinea_or_motifs": [["reprise", "bénéficiaire"], ["bénéficiaire", "lien"]],
        "note": "",
    },
    {
        "id": "Q5",
        "question": "Un locataire âgé aux ressources modestes peut-il recevoir congé sans condition ?",
        "reponse_or": "Non : pas de congé sans offre de relogement, sauf exception tenant à l'âge / aux ressources du bailleur.",
        "alinea_or_motifs": [["soixante-cinq ans"], ["relogement"]],
        "note": "",
    },
    # --- Session 15 : elargissement au-dela de l'art. 15 ----------------
    # Reponses-or = paraphrases du texte indexe ; motifs = extraits litteraux.
    # Currency (LEGIARTI EN VIGUEUR) = verif separee (priorite 3, manifest).
    {
        "id": "Q6",
        "question": "Sur quel indice et dans quelle limite le loyer peut-il etre revise chaque annee ?",
        "reponse_or": "La revision annuelle est plafonnee par la variation de l'indice de reference des loyers (IRL) publie par l'INSEE, sur les douze derniers mois.",
        "alinea_or_motifs": [["indice de référence des loyers"]],
        "note": "art. 17-1 (revision annuelle / IRL).",
    },
    {
        "id": "Q7",
        "question": "Que se passe-t-il si le bailleur n'applique pas la revision du loyer dans l'annee ?",
        "reponse_or": "Il est repute avoir renonce au benefice de la clause de revision pour l'annee ecoulee.",
        "alinea_or_motifs": [["réputé avoir renoncé"]],
        "note": "art. 17-1 (forclusion de la revision).",
    },
    {
        "id": "Q8",
        "question": "A quelle condition le loyer peut-il etre reevalue au renouvellement du bail ?",
        "reponse_or": "Uniquement s'il est manifestement sous-evalue, par reference aux loyers habituellement constates dans le voisinage pour des logements comparables.",
        "alinea_or_motifs": [["manifestement sous-évalué"]],
        "note": "art. 17-2 (reevaluation au renouvellement).",
    },
    {
        "id": "Q9",
        "question": "A combien est plafonne le depot de garantie ?",
        "reponse_or": "Au maximum un mois de loyer en principal.",
        "alinea_or_motifs": [["un mois de loyer en principal"]],
        "note": "art. 22 (plafond du depot).",
    },
    {
        "id": "Q10",
        "question": "Dans quel delai le depot de garantie doit-il etre restitue ?",
        "reponse_or": "Deux mois maximum ; un mois si l'etat des lieux de sortie est conforme a l'etat des lieux d'entree.",
        "alinea_or_motifs": [["délai maximal de deux mois"], ["délai maximal d'un mois"]],
        "note": "art. 22 (delai de restitution).",
    },
    {
        "id": "Q11",
        "question": "Les provisions pour charges doivent-elles etre regularisees ?",
        "reponse_or": "Oui : les provisions font l'objet d'une regularisation annuelle, avec decompte par nature de charges communique un mois avant.",
        "alinea_or_motifs": [["régularisation annuelle"]],
        "note": "art. 23 (regularisation des charges).",
    },
    # --- Session 17 : domaine etat des lieux (art. 3-2 + decret 2016-382) ---
    {
        "id": "Q12",
        "question": "Qui etablit l'etat des lieux si les parties ne s'entendent pas ?",
        "reponse_or": "Un commissaire de justice, a l'initiative de la partie la plus diligente, a frais partages par moitie entre bailleur et locataire.",
        "alinea_or_motifs": [["commissaire de justice", "frais partagés"]],
        "note": "art. 3-2 (etat des lieux a defaut d'accord).",
    },
    {
        "id": "Q13",
        "question": "Dans quel delai le locataire peut-il demander a completer l'etat des lieux d'entree ?",
        "reponse_or": "Dans un delai de dix jours a compter de son etablissement.",
        "alinea_or_motifs": [["dix jours", "d'entrée"]],
        "note": "art. 3-2 (complement de l'etat des lieux d'entree).",
    },
    {
        "id": "Q14",
        "question": "Qu'est-ce que la vetuste et comment les parties peuvent-elles en tenir compte ?",
        "reponse_or": "La vetuste est l'usure ou la deterioration due au temps ou a l'usage normal ; les parties peuvent convenir d'une grille de vetuste.",
        "alinea_or_motifs": [["état d'usure ou de détérioration"], ["grille de vétusté"]],
        "note": "decret 2016-382, art. 4 (vetuste).",
    },
    {
        "id": "Q15",
        "question": "Quelles mentions obligatoires doit comporter l'etat des lieux ?",
        "reponse_or": "Au moins : type d'etat des lieux, date, localisation, parties, releves de compteurs, cles, description piece par piece, signatures.",
        "alinea_or_motifs": [["comporte au moins les informations"]],
        "note": "decret 2016-382, art. 2 (mentions obligatoires).",
    },
    # --- Session 17 : domaine troubles de voisinage (art. 7 + code civil 1253) ---
    {
        "id": "Q16",
        "question": "Un locataire qui cause des nuisances de voisinage manque-t-il a ses obligations ?",
        "reponse_or": "Oui : le locataire doit user paisiblement des locaux et s'abstenir de tout comportement portant atteinte a la securite des personnes ou a leur liberte d'aller et venir.",
        "alinea_or_motifs": [["user paisiblement"], ["sécurité des personnes"]],
        "note": "art. 7 b) (usage paisible / voisinage, version loi 2025-532).",
    },
    {
        "id": "Q17",
        "question": "Qui est responsable d'un trouble excedant les inconvenients normaux de voisinage ?",
        "reponse_or": "Celui qui en est a l'origine (proprietaire, locataire, occupant...) est responsable de plein droit du dommage.",
        "alinea_or_motifs": [["inconvénients normaux de voisinage"]],
        "note": "code civil art. 1253 al. 1 (responsabilite de plein droit).",
    },
    {
        "id": "Q18",
        "question": "La responsabilite pour trouble anormal joue-t-elle si l'activite preexistait a l'arrivee du voisin ?",
        "reponse_or": "Non en principe : exception d'anteriorite (pre-occupation) si l'activite existait avant et reste conforme aux lois et reglements, sans aggravation.",
        "alinea_or_motifs": [["responsabilité n'est pas engagée"], ["existant antérieurement"]],
        "note": "code civil art. 1253 al. 2 (exception d'anteriorite).",
    },
    # --- Session 17 : domaine loyers impayes / expulsion (art. 24 + CPCE) ---
    {
        "id": "Q19",
        "question": "Dans quel delai la clause resolutoire pour impayes produit-elle effet apres le commandement de payer ?",
        "reponse_or": "Six semaines apres un commandement de payer demeure infructueux.",
        "alinea_or_motifs": [["six semaines", "commandement de payer"]],
        "note": "art. 24 I (clause resolutoire, version loi 2023-668).",
    },
    {
        "id": "Q20",
        "question": "A partir de quand et jusqu'a quand court la treve hivernale des expulsions ?",
        "reponse_or": "Du 1er novembre de chaque annee jusqu'au 31 mars de l'annee suivante.",
        "alinea_or_motifs": [["1er novembre", "31 mars"]],
        "note": "CPCE L412-6 (treve hivernale).",
    },
    {
        "id": "Q21",
        "question": "Quel delai minimum doit s'ecouler apres le commandement avant que l'expulsion puisse avoir lieu ?",
        "reponse_or": "Deux mois a compter du commandement (sauf exceptions / mauvaise foi).",
        "alinea_or_motifs": [["deux mois qui suit le commandement"]],
        "note": "CPCE L412-1 (delai de deux mois).",
    },
    {
        "id": "Q22",
        "question": "Quels delais le juge peut-il accorder a l'occupant dont l'expulsion est ordonnee ?",
        "reponse_or": "Des delais qui ne peuvent etre inferieurs a un mois ni superieurs a un an.",
        "alinea_or_motifs": [["inférieure à un mois ni supérieure à un an"]],
        "note": "CPCE L412-4 (duree des delais).",
    },
]


# ===========================================================================
# OUTILS DE MESURE
# ===========================================================================

def get_model_cache():
    for p in MODEL_CACHE_CANDIDATES:
        if p.exists():
            return str(p)
    return None


def chunk_est_alinea_or(texte: str, groupes_motifs) -> bool:
    """Vrai si le chunk contient TOUS les mots d'au moins un groupe de mots-clés.
    Comparaison insensible à la casse."""
    bas = texte.lower()
    for groupe in groupes_motifs:
        if all(mot.lower() in bas for mot in groupe):
            return True
    return False


# ===========================================================================
# JAUGE 1 — CONTEXT RELEVANCE (amont, mesurée maintenant)
# ===========================================================================

def mesurer_context_relevance(model, collection, top_k: int):
    """Pour chaque question : où arrive l'alinéa-or dans les top_k résultats ?
    Renvoie la liste des résultats par question + le bilan agrégé."""
    resultats = []
    for cas in JEU_EVAL:
        q_emb = model.encode([cas["question"]]).tolist()
        res = collection.query(
            query_embeddings=q_emb,
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        docs = res["documents"][0]
        dists = res["distances"][0]

        rang_or = None          # 1-based ; None si l'alinéa-or n'est pas dans le top_k
        proximite_or = None
        for rang, (texte, dist) in enumerate(zip(docs, dists), 1):
            if chunk_est_alinea_or(texte, cas["alinea_or_motifs"]):
                rang_or = rang
                proximite_or = 1 - dist
                break

        # Le top-1 réellement ramené (pour pouvoir vérifier à l'œil ce qui sort en tête)
        top1_extrait = (docs[0][:120].replace("\n", " ") + "…") if docs else "(rien)"
        top1_prox = (1 - dists[0]) if dists else None

        resultats.append({
            "id": cas["id"],
            "question": cas["question"],
            "rang_or": rang_or,
            "proximite_or": proximite_or,
            "top1_extrait": top1_extrait,
            "top1_prox": top1_prox,
            "note": cas["note"],
        })
    return resultats


def afficher_context_relevance(resultats, top_k: int):
    print("\n" + "=" * 74)
    print(f"  JAUGE 1 — CONTEXT RELEVANCE  (recherche seule, top_k={top_k})")
    print("=" * 74)
    for r in resultats:
        statut = "ABSENT du top_k" if r["rang_or"] is None else f"rang {r['rang_or']}"
        prox = "—" if r["proximite_or"] is None else f"{r['proximite_or']:.2f}"
        print(f"\n[{r['id']}] {r['question']}")
        print(f"     alinéa-or : {statut}   |   proximité alinéa-or : {prox}")
        topp = "—" if r["top1_prox"] is None else f"{r['top1_prox']:.2f}"
        print(f"     top-1 ramené (prox {topp}) : {r['top1_extrait']}")
        if r["note"]:
            print(f"     ↳ {r['note']}")

    # --- Bilan agrégé : le réflexe « ne pas juger sur un exemple » ---
    n = len(resultats)
    trouves = [r for r in resultats if r["rang_or"] is not None]
    rang1 = [r for r in trouves if r["rang_or"] == 1]
    prox_moy = (sum(r["proximite_or"] for r in trouves) / len(trouves)) if trouves else None
    rang_moy = (sum(r["rang_or"] for r in trouves) / len(trouves)) if trouves else None

    print("\n" + "-" * 74)
    print("  BILAN CONTEXT RELEVANCE")
    print("-" * 74)
    print(f"  Alinéa-or présent dans le top_k : {len(trouves)}/{n}")
    print(f"  Alinéa-or en rang 1            : {len(rang1)}/{n}")
    if rang_moy is not None:
        print(f"  Rang moyen de l'alinéa-or       : {rang_moy:.2f}  (1 = parfait)")
    if prox_moy is not None:
        print(f"  Proximité moyenne de l'alinéa-or : {prox_moy:.2f}")
    print("-" * 74)
    print("  Lecture : 'rang 1' partout = le bibliothécaire pose toujours le bon")
    print("  alinéa en tête. Un alinéa-or en rang 2+ derrière un distracteur =")
    print("  signal pour le prochain levier (reranking), à MESURER, pas à bricoler.")


# ===========================================================================
# JAUGES 2 & 3 — GROUNDEDNESS / ANSWER RELEVANCE (aval — activées plus tard)
# ===========================================================================

def mesurer_aval(*_args, **_kwargs):
    """ÉTAGE AVAL — NON ACTIVÉ pour l'instant (volontairement).

    Groundedness et Answer Relevance se mesurent sur la RÉPONSE générée par le
    modèle (qwen3:8b). On les branche seulement quand :
      (a) le corpus est enrichi (art. 17, 22, 23 + décrets), et
      (b) on accepte de faire tourner Ollama dans la boucle d'éval.

    Principe prévu, pour mémoire :
      - GROUNDEDNESS  : chaque affirmation (surtout dates/chiffres) de la réponse
        doit se retrouver LITTÉRALEMENT dans un passage ramené. Sinon = invention.
      - ANSWER RELEVANCE : la réponse doit recouvrir la 'reponse_or' (mots-clés
        attendus présents) et rester sur la question posée.
    """
    print("\n" + "=" * 74)
    print("  JAUGES 2 & 3 — GROUNDEDNESS / ANSWER RELEVANCE")
    print("=" * 74)
    print("  NON ACTIVÉES (étage aval). À brancher une fois le corpus enrichi")
    print("  (art. 17 / 22 / 23) et avec le 8B dans la boucle. Voir docstring.")


# ===========================================================================
# PROGRAMME PRINCIPAL
# ===========================================================================

def exporter_resultats(resultats, top_k, collection_name):
    """Écrit un instantané horodaté des mesures (Jauge 1) en Markdown, pour
    archiver chaque éval comme preuve et suivre l'évolution quand le corpus
    s'enrichit. N'ALTÈRE PAS la mesure : relit seulement `resultats`."""
    n = len(resultats)
    trouves = [r for r in resultats if r["rang_or"] is not None]
    rang1 = [r for r in trouves if r["rang_or"] == 1]
    prox_moy = (sum(r["proximite_or"] for r in trouves) / len(trouves)) if trouves else None
    rang_moy = (sum(r["rang_or"] for r in trouves) / len(trouves)) if trouves else None

    date_jour = datetime.date.today().isoformat()
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    dossier = ROOT / "eval" / "resultats"
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"eval_{date_jour}.md"

    L = []
    L.append(f"# Mini-éval RAG droit locatif — {horodatage}")
    L.append("")
    L.append(f"- Collection : `{collection_name}`")
    L.append(f"- Profondeur de recherche : top_k = {top_k}")
    L.append("- Jauge mesurée : **Context Relevance** (amont, recherche seule, sans Ollama)")
    L.append("")
    L.append("## Bilan agrégé")
    L.append("")
    L.append(f"- Alinéa-or présent dans le top_k : **{len(trouves)}/{n}**")
    L.append(f"- Alinéa-or en rang 1 : **{len(rang1)}/{n}**")
    if rang_moy is not None:
        L.append(f"- Rang moyen de l'alinéa-or : **{rang_moy:.2f}** (1 = parfait)")
    if prox_moy is not None:
        L.append(f"- Proximité moyenne de l'alinéa-or : **{prox_moy:.2f}**")
    L.append("")
    L.append("## Détail par question")
    L.append("")
    L.append("| ID | Question | Rang alinéa-or | Proximité alinéa-or | Proximité top-1 |")
    L.append("|----|----------|----------------|---------------------|-----------------|")
    for r in resultats:
        rang = "ABSENT" if r["rang_or"] is None else str(r["rang_or"])
        prox = "—" if r["proximite_or"] is None else f"{r['proximite_or']:.2f}"
        topp = "—" if r["top1_prox"] is None else f"{r['top1_prox']:.2f}"
        q = r["question"].replace("|", "/")
        L.append(f"| {r['id']} | {q} | {rang} | {prox} | {topp} |")
    L.append("")
    L.append("> Rappel (session 7) : les 3 jauges sont AVEUGLES à l'incomplétude")
    L.append("> du corpus. Ces chiffres ne valent que pour la recherche DANS les")
    L.append("> textes indexés ; la réponse-or (juriste) reste l'œil sur le trou.")
    L.append("")

    chemin.write_text("\n".join(L), encoding="utf-8")
    return chemin


def main():
    parser = argparse.ArgumentParser(
        description="Mini-éval RAG droit locatif — jauge Context Relevance (amont)."
    )
    parser.add_argument("-k", "--top-k", type=int, default=4,
                        help="Nombre d'extraits remontés par question (défaut 4).")
    parser.add_argument("--collection", default="droit_locatif_v1")
    parser.add_argument("--aval", action="store_true",
                        help="(réservé) afficher l'étage aval, non activé pour l'instant.")
    parser.add_argument("--no-export", action="store_true",
                        help="ne pas écrire le fichier de résultats horodaté.")
    args = parser.parse_args()

    model = SentenceTransformer(MODEL_NAME, cache_folder=get_model_cache())
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        collection = client.get_collection(args.collection)
    except Exception:
        print(f"ERREUR : collection '{args.collection}' introuvable.")
        print("→ Lance d'abord : python scripts/build_index.py")
        return

    resultats = mesurer_context_relevance(model, collection, args.top_k)
    afficher_context_relevance(resultats, args.top_k)

    if not args.no_export:
        chemin = exporter_resultats(resultats, args.top_k, args.collection)
        print(f"\nRésultats archivés : {chemin}")

    if args.aval:
        mesurer_aval()

    print("\n(Rappel : les réponses-or et mots-clés sont des CANDIDATS à vérifier")
    print(" sur le texte réel de l'art. 15. Ajuste les mots-clés si un alinéa-or")
    print(" n'est pas détecté — sans toucher à la logique de mesure.)")


if __name__ == "__main__":
    main()
