# Fiche — Le harnais qui donne des mains à qwen3 (brique *faire*)
*Option C du `guide_ollama_agentique.md`. Machine : Mac M4 16 Go. Modèle : qwen3:8b.*

---

## 1. Ce qu'on a construit, en une phrase
Un petit programme Python (`harnais_ollama.py`) qui prend ta demande, la donne à
qwen3, **exécute les actions fichiers que le modèle réclame**, et lui renvoie le
résultat — en boucle, jusqu'à la réponse finale.

C'est exactement ce que je fais quand je modifie tes fichiers. La différence :
ici le « cerveau » est **local** (RGPD), et **tu contrôles chaque permission**.

## 2. Le mécanisme (à ancrer)
> Le modèle est un **cerveau dans un bocal** : il sait parler, pas agir.
> Le harnais est le **robot** qui lui prête des bras.

La boucle :

1. tu écris une demande ;
2. le modèle **réclame un outil** (« lis `bail.txt` », « écris ceci ») ;
3. **le script exécute vraiment** l'action ;
4. le script **renvoie le résultat** au modèle ;
5. retour en 2 jusqu'à ce que le modèle n'ait plus besoin d'outil → réponse finale.

**Le point clé : c'est LE SCRIPT qui écrit, pas le modèle.** Le modèle ne fait
que *demander*. C'est pour ça que tu peux mettre des garde-fous : tu es entre la
demande et l'exécution.

## 3. Les 3 « mains » (outils)
| Outil | Ce qu'il fait | Risque |
|---|---|---|
| `lister_dossier` | voit ce qui existe | aucun (lecture) |
| `lire_fichier` | lit un fichier texte | aucun (lecture) |
| `ecrire_fichier` | crée/remplace un fichier | **écriture → validation demandée** |

## 4. Les garde-fous (tes règles, codées en dur)
- **Périmètre** : tout est confiné au `--dossier` que tu passes au lancement. Si
  le modèle tente de sortir (`../../`), le script **refuse**. (sécurité + RGPD)
- **Dossiers trop larges refusés** : le script **refuse de démarrer** sur ta
  racine, ta maison, Bureau, Documents, Téléchargements. Oblige à un dossier dédié.
- **Secrets protégés** : les fichiers sensibles (`.env`, clés `.pem`/`.key`,
  `.ssh`, `id_rsa`, `password`, `credentials`…) et tout fichier caché (`.`) sont
  **invisibles au modèle** : ni listés, ni lisibles, ni écrasables.
- **Validation humaine** : avant toute écriture, le script t'affiche le contenu
  et attend ton `o`. Rien ne s'écrit sans ton accord.
- **Journal RGPD** : chaque action (lister/lire/écrire/refus) est inscrite,
  horodatée, dans `journal_harnais.log` (lui-même invisible au modèle). Traçabilité.
- **Plafond de lecture** : un fichier trop long est tronqué (anti-saturation mémoire).
- **Confidentialité du cerveau** : avec `harnais_ollama.py`, le modèle tourne en
  **local** → aucune donnée ne quitte ton Mac. (La variante LM Studio reste locale
  aussi, via son serveur `localhost`.)
- **Mémoire** : `NUM_CTX = 8192` + historique borné (`MAX_HISTORIQUE = 24`) →
  raisonnable pour 16 Go. Tape `nouveau` pour effacer le fil.
- **Anti-boucle** : `MAX_TOURS = 12` arrête une boucle qui partirait en vrille.
- **Conseil** : travaille dans un **dossier git** → chaque écriture est annulable.

## 5. Comment le lancer (sur TON Mac, env `ia_projects`)
```bash
# 1) le moteur tourne et le modèle est là
ollama serve
ollama pull qwen3:8b

# 2) la librairie cliente
pip install ollama

# 3) on lance le harnais sur un dossier de TEST (jamais tout le disque)
cd ~/Projects/assistant-gestion-locative/harnais_faire
python harnais_ollama.py --dossier "~/Projects/_bac_a_sable_harnais"
```

Crée d'abord un dossier de test vide (`_bac_a_sable_harnais`) avec 1–2 fichiers
texte, et fais tes premiers essais **là**, pas sur tes vrais fichiers.

## 6. Premiers tests à faire (du plus simple au plus dur)
1. « Liste les fichiers du dossier. » → doit appeler `lister_dossier`.
2. « Lis `note.txt` et résume-le. » → `lire_fichier` puis résumé.
3. « Crée `lettre.txt` avec un modèle de relance de loyer impayé. » → `ecrire_fichier`
   (il te demandera de valider).
4. Tâche un peu plus longue : « Lis `bail.txt`, et écris `conge.txt` : un congé
   pour vente conforme. » → enchaîne lecture + écriture.

**Observe** : à chaque tour, le script affiche `🔧 le modèle réclame : …`. C'est
ta fenêtre sur le « raisonnement-action » de qwen3.

## 7. À quoi s'attendre (honnête)
- Sur les tâches **simples et bien cadrées** (1–3 étapes) : qwen3 s'en sort bien.
- Sur les tâches **longues/ambiguës** : il se perd, oublie une étape, ou boucle.
  C'est normal pour un 8B local. Cadre serré = bons résultats.
- Si le tool-calling déraille (il « parle » au lieu d'appeler l'outil) : reformule
  ta demande de façon plus impérative (« Utilise lister_dossier puis… »).

## 8. Lien avec ton produit et tes livrets
Ce harnais **est** le prototype de la brique *faire* de l'assistant locatif.
- Intermédiaire **ch. 1–3 (skills)** : un skill `.md` = une « recette » que ce
  harnais pourrait charger.
- Intermédiaire **ch. 9 (MCP)** : le MCP est la **version standardisée** de ce
  qu'on vient de coder à la main (un serveur qui expose proprement les outils).
  Comprendre ce script, c'est comprendre à quoi sert le MCP.

## 9. Deux moteurs au choix (même harnais)
- `harnais_ollama.py` → cerveau servi par **Ollama** (`pip install ollama`).
- `harnais_lmstudio.py` → cerveau servi par **LM Studio** (`pip install openai`),
  via son serveur local (onglet Developer → START SERVER, port 1234). Règle la
  longueur de contexte **dans LM Studio** au chargement du modèle (~8192).

**Les mains, les garde-fous et la boucle sont identiques.** Seule la façon
d'appeler le cerveau change. C'est la preuve concrète de la notion 1 : on peut
changer de *moteur* sans changer le reste.

---
*Conception et pilotage humain ; implémentation Python assistée par IA ; exécution locale sur Mac (Ollama).*
