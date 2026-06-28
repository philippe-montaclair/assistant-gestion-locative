#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Harnais agentique maison — VARIANTE LM STUDIO
=============================================

Même idée que harnais_ollama.py, mais le « cerveau » est servi par LM STUDIO
au lieu d'Ollama. Tout le reste (boucle, 3 outils, garde-fous) est identique.

Pourquoi une variante ? LM Studio offre une jolie fenêtre (vitrine client) et
expose une API « compatible OpenAI ». Seule la façon d'APPELER le modèle change ;
les mains (lire/écrire/lister) et les garde-fous ne bougent pas.

Différences avec la version Ollama (les seules) :
    - on parle au serveur local de LM Studio (http://localhost:1234/v1) ;
    - on utilise la librairie 'openai' comme client ;
    - les arguments d'outils arrivent en TEXTE JSON -> on fait json.loads ;
    - chaque réponse d'outil renvoie l'identifiant de l'appel (tool_call_id).

Prérequis (sur TON Mac) :
    1. Ouvre l'appli LM Studio.
    2. Télécharge et CHARGE un modèle qui sait appeler des outils (ex. qwen3-8b).
       Dans LM Studio, règle la LONGUEUR DE CONTEXTE à ~8192 (équiv. NUM_CTX).
    3. Onglet « Developer / Local Server » -> START SERVER (port 1234).
    4. Dans ton env conda ia_projects :  pip install openai

Lancement :
    python harnais_lmstudio.py --dossier "./_bac_a_sable_harnais" --modele "qwen/qwen3-8b"

    (le nom du modèle est celui affiché dans LM Studio ; si un seul modèle est
     chargé, tu peux souvent laisser la valeur par défaut.)
"""

import argparse
import json
import sys
from pathlib import Path

try:
    from openai import OpenAI
except ImportError:
    print("ERREUR : la librairie 'openai' n'est pas installée.")
    print("Dans ton env conda ia_projects, lance : pip install openai")
    sys.exit(1)


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

URL_LMSTUDIO = "http://localhost:1234/v1"  # serveur local de LM Studio
MODELE = "qwen/qwen3-8b"                    # nom affiché dans LM Studio
MAX_TOURS = 12                             # garde-fou anti-boucle infinie
MAX_HISTORIQUE = 24                        # nb max de messages gardés (hors système)
# Rappel : la longueur de contexte (équiv. NUM_CTX) se règle DANS LM Studio,
# au chargement du modèle — pas ici.

# --- Confidentialité ---
TAILLE_MAX_LECTURE = 100_000     # caractères max lus dans un fichier (anti-dump)
JOURNAL = "journal_harnais.log"  # journal horodaté des actions (traçabilité RGPD)
MOTIFS_SENSIBLES = (
    ".env", ".pem", ".key", ".ppk", ".p12", ".pfx", "id_rsa", "id_ed25519",
    ".ssh", ".aws", ".gnupg", "secret", "password", "credentials", ".htpasswd",
)
DOSSIERS_INTERDITS = {
    Path("/").resolve(),
    Path.home().resolve(),
    (Path.home() / "Desktop").resolve(),
    (Path.home() / "Documents").resolve(),
    (Path.home() / "Downloads").resolve(),
}

DOSSIER_RACINE: Path = Path.cwd()  # défini au lancement (--dossier)


# ===========================================================================
# 2. SÉCURITÉ : empêcher toute sortie du dossier racine + protéger les secrets
# ===========================================================================

def chemin_sur(chemin_relatif: str) -> Path:
    """Recolle un chemin demandé par le modèle à DOSSIER_RACINE et VÉRIFIE
    qu'il reste à l'intérieur. Toute tentative de sortie ('../..') est refusée."""
    cible = (DOSSIER_RACINE / chemin_relatif).resolve()
    racine = DOSSIER_RACINE.resolve()
    if racine != cible and racine not in cible.parents:
        raise PermissionError(
            f"Refusé : '{chemin_relatif}' sort du dossier autorisé."
        )
    return cible


def est_sensible(nom: str) -> bool:
    """Vrai si le nom ressemble à un secret ou est un fichier caché ('.')."""
    bas = nom.lower()
    if bas.startswith(".") and bas not in (".",):
        return True
    return any(motif in bas for motif in MOTIFS_SENSIBLES)


def journaliser(action: str, detail: str) -> None:
    """Ligne horodatée dans le journal (traçabilité RGPD). Jamais lisible par le modèle."""
    from datetime import datetime
    ligne = f"{datetime.now().isoformat(timespec='seconds')}\t{action}\t{detail}\n"
    try:
        with open(DOSSIER_RACINE / JOURNAL, "a", encoding="utf-8") as f:
            f.write(ligne)
    except Exception:
        pass


# ===========================================================================
# 3. LES 3 OUTILS (les « mains » du modèle) — identiques à la version Ollama
# ===========================================================================

def lister_dossier(sous_dossier: str = ".") -> str:
    cible = chemin_sur(sous_dossier)
    if not cible.exists():
        return f"(le dossier '{sous_dossier}' n'existe pas)"
    entrees = []
    for e in sorted(cible.iterdir()):
        if est_sensible(e.name) or e.name == JOURNAL:
            continue
        marque = "/" if e.is_dir() else ""
        entrees.append(f"{e.name}{marque}")
    journaliser("lister", sous_dossier)
    return "\n".join(entrees) if entrees else "(dossier vide)"


def lire_fichier(chemin: str) -> str:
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
    """Écrit un fichier — APRÈS validation humaine (le seul geste 'dangereux')."""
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


OUTILS = {
    "lister_dossier": lister_dossier,
    "lire_fichier": lire_fichier,
    "ecrire_fichier": ecrire_fichier,
}

# Catalogue d'outils au format OpenAI (= le format que LM Studio attend).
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
                        "description": "Chemin relatif du dossier. '.' pour la racine.",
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
                        "description": "Contenu texte complet à écrire.",
                    },
                },
                "required": ["chemin", "contenu"],
            },
        },
    },
]


# ===========================================================================
# 4. INSTRUCTION SYSTÈME (identique à la version Ollama)
# ===========================================================================

SYSTEME = (
    "/no_think\n"
    "Tu es un assistant de gestion locative qui travaille en local, sur les "
    "fichiers d'un seul dossier. Tu disposes de trois outils : lister_dossier, "
    "lire_fichier, ecrire_fichier. Règles :\n"
    "- Pour lister le dossier courant, appelle lister_dossier SANS argument "
    "(ou avec sous_dossier='.'). N'invente jamais un nom de sous-dossier.\n"
    "- Pour connaître l'existant, LISTE puis LIS les fichiers avant d'agir.\n"
    "- N'invente jamais le contenu d'un fichier : lis-le.\n"
    "- Quand tu écris, produis un contenu complet et propre.\n"
    "- Si tu n'es pas sûr, dis-le et demande une précision plutôt que d'inventer.\n"
    "- Réponds en français, simplement."
)


# ===========================================================================
# 5. LA BOUCLE AGENTIQUE (version OpenAI/LM Studio)
# ===========================================================================

def limiter_historique(messages: list) -> None:
    """Garde le message système + les MAX_HISTORIQUE derniers messages."""
    if len(messages) > MAX_HISTORIQUE + 1:
        del messages[1:len(messages) - MAX_HISTORIQUE]


def boucle_agentique(client: "OpenAI", modele: str, messages: list) -> None:
    """'messages' est l'HISTORIQUE partagé. Le dernier message doit déjà être
    la demande de l'utilisateur."""

    for tour in range(1, MAX_TOURS + 1):
        reponse = client.chat.completions.create(
            model=modele,
            messages=messages,
            tools=SCHEMA_OUTILS,
            temperature=0.2,  # bas = plus stable pour l'agentique
        )
        message = reponse.choices[0].message
        appels = message.tool_calls

        if not appels:
            print("\n🟢 Réponse du modèle :\n")
            print(message.content or "(vide)")
            return

        # On enregistre la décision du modèle (avec ses appels d'outils) dans l'historique.
        messages.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": a.id,
                    "type": "function",
                    "function": {"name": a.function.name, "arguments": a.function.arguments},
                }
                for a in appels
            ],
        })

        # On exécute chaque outil réclamé.
        for appel in appels:
            nom = appel.function.name
            try:
                args = json.loads(appel.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            print(f"\n🔧 [tour {tour}] le modèle réclame : {nom}({args})")

            fonction = OUTILS.get(nom)
            if fonction is None:
                resultat = f"ERREUR : outil inconnu '{nom}'."
            else:
                try:
                    resultat = fonction(**args)
                except Exception as e:
                    resultat = f"ERREUR pendant '{nom}' : {e}"

            # On renvoie le résultat AU BON appel (via tool_call_id).
            messages.append({
                "role": "tool",
                "tool_call_id": appel.id,
                "content": str(resultat),
            })

    print("\n🟠 Limite de tours atteinte (MAX_TOURS). Boucle arrêtée par sécurité.")


# ===========================================================================
# 6. PROGRAMME PRINCIPAL
# ===========================================================================

def main() -> None:
    global DOSSIER_RACINE

    parser = argparse.ArgumentParser(
        description="Harnais agentique local via LM Studio — donne des mains au modèle sur UN dossier."
    )
    parser.add_argument("--dossier", required=True,
                        help="Dossier de travail autorisé (rien possible en dehors).")
    parser.add_argument("--modele", default=MODELE,
                        help=f"Nom du modèle chargé dans LM Studio (défaut : {MODELE}).")
    parser.add_argument("--url", default=URL_LMSTUDIO,
                        help=f"URL du serveur LM Studio (défaut : {URL_LMSTUDIO}).")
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

    # api_key bidon : LM Studio ne vérifie pas la clé, mais le client en exige une.
    client = OpenAI(base_url=args.url, api_key="lm-studio")

    print("=" * 60)
    print("  Harnais agentique local (LM Studio) — le modèle a des mains")
    print("=" * 60)
    print(f"  Dossier autorisé : {DOSSIER_RACINE}")
    print(f"  Serveur LM Studio: {args.url}")
    print(f"  Modèle           : {args.modele}")
    print("  Tape ta demande. 'quitter' pour sortir. 'nouveau' pour oublier le fil.")
    print("=" * 60)

    # Historique partagé : garde la mémoire d'une demande à l'autre.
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
        try:
            boucle_agentique(client, args.modele, messages)
            limiter_historique(messages)
        except Exception as e:
            print(f"\n⚠️  Erreur de connexion au modèle : {e}")
            print("Vérifie que le serveur LM Studio tourne (START SERVER) et qu'un modèle est chargé.")


if __name__ == "__main__":
    main()
