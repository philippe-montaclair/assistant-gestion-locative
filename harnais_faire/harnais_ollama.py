#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harnais agentique maison — Option C du guide_ollama_agentique.md
================================================================

But : donner des « mains » à un modèle local (qwen3:8b via Ollama) pour qu'il
puisse LIRE, ÉCRIRE et LISTER des fichiers dans UN dossier précis — comme le
fait Claude, mais en local, RGPD, sous ton contrôle.

Rappel du mécanisme (mémento notion 1) :
    le modèle = un cerveau dans un bocal : il sait PARLER, pas AGIR.
    ce script = le robot qui lui prête des bras.
    1) on envoie ta demande au modèle ;
    2) le modèle RÉCLAME un outil (« lis tel fichier », « écris ceci ») ;
    3) CE SCRIPT exécute vraiment l'action ;
    4) on renvoie le résultat au modèle ; la boucle recommence ;
    5) quand le modèle n'a plus besoin d'outil, il donne sa réponse finale.

C'EST LE SCRIPT QUI ÉCRIT LES FICHIERS, PAS LE MODÈLE. Le modèle ne fait que
demander. Garder ça en tête, c'est comprendre toute l'agentique.

Garde-fous (guide §3, et ta règle verrouillée « ne jamais faire confiance à une
IA non vérifiable ») :
    - PÉRIMÈTRE : tout est confiné à DOSSIER_RACINE. Aucune sortie possible.
    - VALIDATION HUMAINE : toute ÉCRITURE demande ton « oui » avant d'exécuter.
    - MÉMOIRE : NUM_CTX raisonnable (8192) pour tenir sur 16 Go.
    - TRAÇABILITé : travaille de préférence dans un dossier git (pour annuler).

Prérequis (à exécuter sur TON Mac, env conda ia_projects) :
    ollama serve            # le moteur doit tourner
    ollama pull qwen3:8b    # le modèle doit être présent
    pip install ollama      # la librairie cliente Python

Lancement :
    python harnais_ollama.py --dossier "/chemin/vers/mon/dossier_de_travail"
"""

import argparse
import datetime
import os
import subprocess
import sys
from pathlib import Path

try:
    import ollama
except ImportError:
    print("ERREUR : la librairie 'ollama' n'est pas installée.")
    print("Dans ton env conda ia_projects, lance : pip install ollama")
    sys.exit(1)


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

MODELE = "qwen3:8b"      # le modèle local qui « réfléchit »
NUM_CTX = 8192           # taille de la fenêtre de contexte (mémoire de travail)
MAX_TOURS = 12           # garde-fou anti-boucle infinie
MAX_HISTORIQUE = 24      # nb max de messages gardés (hors système) -> borne la mémoire

# --- Confidentialité ---
TAILLE_MAX_LECTURE = 100_000     # caractères max lus dans un fichier (anti-dump)
JOURNAL = "journal_harnais.log"  # journal horodaté des actions (traçabilité RGPD)
# Fichiers JAMAIS lus ni listés (secrets), même dans le dossier autorisé :
MOTIFS_SENSIBLES = (
    ".env", ".pem", ".key", ".ppk", ".p12", ".pfx", "id_rsa", "id_ed25519",
    ".ssh", ".aws", ".gnupg", "secret", "password", "credentials", ".htpasswd",
)
# Dossiers trop larges sur lesquels on REFUSE de lancer le harnais :
DOSSIERS_INTERDITS = {
    Path("/").resolve(),
    Path.home().resolve(),
    (Path.home() / "Desktop").resolve(),
    (Path.home() / "Documents").resolve(),
    (Path.home() / "Downloads").resolve(),
}

# DOSSIER_RACINE est défini au lancement (--dossier). TOUT est confiné dedans.
DOSSIER_RACINE: Path = Path.cwd()


# ===========================================================================
# 2. SÉCURITÉ : empêcher toute sortie du dossier racine
# ===========================================================================

def chemin_sur(chemin_relatif: str) -> Path:
    """Transforme un chemin demandé par le modèle en chemin absolu SÛR.

    Le modèle ne voit que des chemins relatifs (ex. 'lettres/conge.txt').
    On les recolle à DOSSIER_RACINE, puis on VÉRIFIE que le résultat reste
    bien à l'intérieur. Si le modèle tente '../../etc/passwd', on refuse.
    """
    cible = (DOSSIER_RACINE / chemin_relatif).resolve()
    racine = DOSSIER_RACINE.resolve()
    if racine != cible and racine not in cible.parents:
        raise PermissionError(
            f"Refusé : '{chemin_relatif}' sort du dossier autorisé."
        )
    return cible


def est_sensible(nom: str) -> bool:
    """Vrai si le nom de fichier ressemble à un secret (clé, mot de passe…)
    ou est un fichier caché (commence par '.'). On ne le lit ni ne le liste."""
    bas = nom.lower()
    if bas.startswith(".") and bas not in (".",):
        return True
    return any(motif in bas for motif in MOTIFS_SENSIBLES)


def journaliser(action: str, detail: str) -> None:
    """Écrit une ligne horodatée dans le journal (traçabilité RGPD).
    Le journal vit dans le dossier autorisé ; il n'est jamais lisible par le modèle."""
    from datetime import datetime
    ligne = f"{datetime.now().isoformat(timespec='seconds')}\t{action}\t{detail}\n"
    try:
        with open(DOSSIER_RACINE / JOURNAL, "a", encoding="utf-8") as f:
            f.write(ligne)
    except Exception:
        pass  # le journal ne doit jamais casser une action


# ===========================================================================
# 3. LES 4 OUTILS (les « mains » du modèle)
#    Chaque fonction fait UNE chose, simple et vérifiable.
# ===========================================================================

def lister_dossier(sous_dossier: str = ".") -> str:
    """Liste les fichiers et dossiers d'un (sous-)dossier (secrets masqués)."""
    cible = chemin_sur(sous_dossier)
    if not cible.exists():
        return f"(le dossier '{sous_dossier}' n'existe pas)"
    entrees = []
    for e in sorted(cible.iterdir()):
        if est_sensible(e.name) or e.name == JOURNAL:
            continue  # on ne révèle pas les fichiers sensibles ni le journal
        marque = "/" if e.is_dir() else ""
        entrees.append(f"{e.name}{marque}")
    journaliser("lister", sous_dossier)
    return "\n".join(entrees) if entrees else "(dossier vide)"


def lire_fichier(chemin: str) -> str:
    """Renvoie le contenu texte d'un fichier (secrets refusés, taille plafonnée)."""
    cible = chemin_sur(chemin)
    if est_sensible(cible.name) or cible.name == JOURNAL:
        journaliser("lire-REFUSÉ", chemin)
        return f"REFUSÉ : '{chemin}' est un fichier sensible, lecture interdite."
    if not cible.exists():
        return f"(le fichier '{chemin}' n'existe pas)"
    if not cible.is_file():
        return f"('{chemin}' n'est pas un fichier)"
    try:
        contenu = cible.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"('{chemin}' n'est pas un fichier texte lisible)"
    journaliser("lire", chemin)
    if len(contenu) > TAILLE_MAX_LECTURE:
        return contenu[:TAILLE_MAX_LECTURE] + "\n[…fichier tronqué (trop long)…]"
    return contenu


def ecrire_fichier(chemin: str, contenu: str) -> str:
    """Écrit (ou écrase) un fichier — APRÈS validation humaine.

    C'est la seule action « dangereuse » : on demande TON accord avant
    d'exécuter. Tu vois ce qui va être écrit, et tu décides.
    """
    cible = chemin_sur(chemin)
    if est_sensible(cible.name) or cible.name == JOURNAL:
        journaliser("écrire-REFUSÉ", chemin)
        return f"REFUSÉ : '{chemin}' est un nom de fichier sensible, écriture interdite."
    print("\n" + "-" * 60)
    print(f"✍️  Le modèle veut ÉCRIRE dans : {chemin}")
    print("-" * 60)
    apercu = contenu if len(contenu) < 800 else contenu[:800] + "\n[…tronqué…]"
    print(apercu)
    print("-" * 60)
    reponse = input("Autoriser l'écriture ? [o/N] ").strip().lower()
    if reponse not in ("o", "oui", "y", "yes"):
        journaliser("écrire-REFUSÉ-humain", chemin)
        return "ÉCRITURE REFUSÉE par l'utilisateur. Fichier inchangé."
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(contenu, encoding="utf-8")
    journaliser("écrire", f"{chemin} ({len(contenu)} car.)")
    return f"OK : {len(contenu)} caractères écrits dans '{chemin}'."


def chercher_droit(question: str) -> str:
    """4e MAIN (LECTURE SEULE) : interroge le RAG droit locatif.

    Lance scripts/retrieve.py avec la question et renvoie les passages de loi
    trouves AVEC leur source (titre + URL Legifrance). Cet outil NE FAIT QUE
    CHERCHER : il n'ecrit rien, ne modifie rien. C'est la bibliotheque que le
    modele consulte au lieu de reciter la loi de memoire.
    """
    retrieve = Path(__file__).resolve().parent.parent / "scripts" / "retrieve.py"
    if not retrieve.is_file():
        return f"(RAG indisponible : {retrieve} introuvable. As-tu lance build_index.py ?)"
    try:
        res = subprocess.run(
            [sys.executable, str(retrieve), question],
            capture_output=True, text=True, timeout=180,
        )
    except Exception as e:
        return f"(RAG : erreur d'execution : {e})"
    sortie = (res.stdout or "").strip()
    journaliser("chercher_droit", question)
    if not sortie:
        details = (res.stderr or "").strip()[:300]
        return f"(RAG : aucun passage renvoye. {details})"
    return sortie


# Table de routage : nom réclamé par le modèle -> fonction Python réelle.
OUTILS = {
    "lister_dossier": lister_dossier,
    "lire_fichier": lire_fichier,
    "ecrire_fichier": ecrire_fichier,
    "chercher_droit": chercher_droit,
}

# Description des outils AU FORMAT que le modèle comprend (« function calling »).
# C'est ce catalogue qui permet à qwen3 de savoir quels outils existent et
# quels arguments fournir.
SCHEMA_OUTILS = [
    {
        "type": "function",
        "function": {
            "name": "lister_dossier",
            "description": "Liste les fichiers et sous-dossiers d'un dossier.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sous_dossier": {
                        "type": "string",
                        "description": "Chemin relatif du dossier à lister. '.' pour la racine.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lire_fichier",
            "description": "Renvoie le contenu texte d'un fichier.",
            "parameters": {
                "type": "object",
                "properties": {
                    "chemin": {
                        "type": "string",
                        "description": "Chemin relatif du fichier à lire.",
                    }
                },
                "required": ["chemin"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ecrire_fichier",
            "description": "Écrit ou remplace un fichier texte (validation humaine demandée).",
            "parameters": {
                "type": "object",
                "properties": {
                    "chemin": {
                        "type": "string",
                        "description": "Chemin relatif du fichier à écrire.",
                    },
                    "contenu": {
                        "type": "string",
                        "description": "Contenu texte complet à écrire dans le fichier.",
                    },
                },
                "required": ["chemin", "contenu"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "chercher_droit",
            "description": (
                "Cherche dans le corpus de droit locatif (RAG) les passages de "
                "loi pertinents et renvoie leur texte AVEC la source (article + "
                "URL Legifrance). A utiliser AVANT d'affirmer un delai, un "
                "preavis ou une mention obligatoire. Lecture seule."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "Question de droit en langage courant, ex. 'preavis conge pour vente bailleur'.",
                    }
                },
                "required": ["question"],
            },
        },
    },
]


# ===========================================================================
# 4. L'INSTRUCTION SYSTÈME (le « caractère » du modèle dans ce harnais)
# ===========================================================================

# Date du jour RÉELLE, injectée dans l'instruction système : le modèle n'a
# ainsi jamais à deviner une date (fix structurel session 14).
_MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
            "août", "septembre", "octobre", "novembre", "décembre"]


def date_du_jour_fr() -> str:
    d = datetime.date.today()
    return f"{d.day} {_MOIS_FR[d.month - 1]} {d.year}"


DATE_DU_JOUR = date_du_jour_fr()

SYSTEME = (
    "/no_think\n"
    "Tu es un assistant de gestion locative qui travaille en local, sur les "
    "fichiers d'un seul dossier. Tu disposes de quatre outils : lister_dossier, "
    "lire_fichier, ecrire_fichier, chercher_droit. Règles :\n"
    "- Pour lister le dossier courant, appelle lister_dossier SANS argument "
    "(ou avec sous_dossier='.'). N'invente jamais un nom de sous-dossier.\n"
    "- Pour connaître l'existant, LISTE puis LIS les fichiers avant d'agir.\n"
    "- N'invente jamais le contenu d'un fichier : lis-le.\n"
    "- DROIT : tu ne récites JAMAIS la loi de mémoire. Avant d'affirmer un "
    "délai de préavis, un motif ou une mention obligatoire, appelle "
    "chercher_droit, et CITE l'article + l'URL renvoyés. Si chercher_droit "
    "ne renvoie rien d'utile, écris [À COMPLÉTER] et ne devine pas.\n"
    f"- DATE DU JOUR : aujourd'hui, nous sommes le {DATE_DU_JOUR}. Utilise "
    "EXACTEMENT cette date pour la case date_du_jour (date d'écriture de la "
    "lettre), au format « jj mois aaaa ». Ne devine jamais la date du jour.\n"
    "- Ne cite une DATE ou un CHIFFRE (délai, prix, durée) que s'il figure "
    "LITTÉRALEMENT dans le passage renvoyé par chercher_droit ; sinon écris "
    "[À COMPLÉTER]. Cite la phrase exacte qui répond, sans la reformuler.\n"
    "- Quand tu écris, produis un contenu complet et propre.\n"
    "- Si tu n'es pas sûr, dis-le et demande une précision plutôt que d'inventer.\n"
    "- Réponds en français, simplement."
)


# ===========================================================================
# 5. LA BOUCLE AGENTIQUE (le cœur du harnais)
# ===========================================================================

def limiter_historique(messages: list) -> None:
    """Garde le message système + les MAX_HISTORIQUE derniers messages.
    Empêche la mémoire (et donc la facture en tokens) de gonfler sans fin."""
    if len(messages) > MAX_HISTORIQUE + 1:
        del messages[1:len(messages) - MAX_HISTORIQUE]


def boucle_agentique(client: "ollama.Client", messages: list) -> None:
    """Fait tourner la boucle penser -> réclamer un outil -> exécuter, jusqu'à
    la réponse finale du modèle (ou la limite MAX_TOURS).

    'messages' est l'HISTORIQUE partagé (avec la mémoire des échanges précédents).
    Le dernier message doit déjà être la demande de l'utilisateur."""

    for tour in range(1, MAX_TOURS + 1):
        reponse = client.chat(
            model=MODELE,
            messages=messages,
            tools=SCHEMA_OUTILS,
            options={"num_ctx": NUM_CTX},
        )
        message = reponse["message"]
        messages.append(message)  # on garde l'historique (la mémoire de la boucle)

        appels = message.get("tool_calls")
        if not appels:
            # Pas d'outil réclamé => c'est la réponse finale.
            print("\n🟢 Réponse du modèle :\n")
            print(message.get("content", "(vide)"))
            return

        # Le modèle a réclamé un ou plusieurs outils : on les exécute.
        for appel in appels:
            nom = appel["function"]["name"]
            args = appel["function"].get("arguments", {}) or {}
            print(f"\n🔧 [tour {tour}] le modèle réclame : {nom}({args})")

            fonction = OUTILS.get(nom)
            if fonction is None:
                resultat = f"ERREUR : outil inconnu '{nom}'."
            else:
                try:
                    resultat = fonction(**args)
                except Exception as e:  # garde-fou : une erreur ne crashe pas la boucle
                    resultat = f"ERREUR pendant '{nom}' : {e}"

            # On renvoie le résultat de l'outil au modèle pour qu'il continue.
            # 'name' aide certaines versions d'Ollama à relier le résultat
            # au bon appel d'outil.
            messages.append({
                "role": "tool",
                "name": nom,
                "content": str(resultat),
            })

    print("\n🟠 Limite de tours atteinte (MAX_TOURS). Boucle arrêtée par sécurité.")


# ===========================================================================
# 6. PROGRAMME PRINCIPAL
# ===========================================================================

def main() -> None:
    global DOSSIER_RACINE

    parser = argparse.ArgumentParser(
        description="Harnais agentique local (Ollama) — donne des mains à qwen3 sur UN dossier."
    )
    parser.add_argument(
        "--dossier",
        required=True,
        help="Dossier de travail autorisé (le modèle ne peut rien faire en dehors).",
    )
    parser.add_argument(
        "--modele",
        default=MODELE,
        help=f"Modèle Ollama à utiliser (défaut : {MODELE}).",
    )
    args = parser.parse_args()

    racine = Path(args.dossier).expanduser().resolve()
    if not racine.is_dir():
        print(f"ERREUR : '{racine}' n'est pas un dossier existant.")
        sys.exit(1)
    if racine in DOSSIERS_INTERDITS:
        print(f"REFUSÉ : '{racine}' est un dossier trop large (maison/bureau/racine).")
        print("Choisis un dossier de travail DÉDIÉ et étroit (ex. un sous-dossier de projet).")
        sys.exit(1)
    DOSSIER_RACINE = racine

    client = ollama.Client()

    print("=" * 60)
    print("  Harnais agentique local — qwen3 a des mains (dans CE dossier)")
    print("=" * 60)
    print(f"  Dossier autorisé : {DOSSIER_RACINE}")
    print(f"  Modèle           : {args.modele}")
    print(f"  Fenêtre contexte : {NUM_CTX} tokens")
    print("  Tape ta demande. 'quitter' pour sortir. 'nouveau' pour oublier le fil.")
    print("=" * 60)

    # Historique partagé : il GARDE la mémoire d'une demande à l'autre.
    # Tu peux donc enchaîner « oui », « réécris-le », « change la date »...
    messages = [{"role": "system", "content": SYSTEME}]

    while True:
        try:
            demande = input("\n👤 Ta demande > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir.")
            break
        if demande.lower() in ("quitter", "quit", "exit", "q"):
            print("Au revoir.")
            break
        if demande.lower() in ("nouveau", "reset", "oublie"):
            messages = [{"role": "system", "content": SYSTEME}]
            print("🧹 Fil oublié. On repart sur une page blanche.")
            continue
        if not demande:
            continue
        messages.append({"role": "user", "content": demande})
        boucle_agentique(client, messages)
        limiter_historique(messages)


if __name__ == "__main__":
    main()
