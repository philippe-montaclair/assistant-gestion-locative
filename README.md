# Assistant de gestion locative — RAG droit locatif, IA locale (RGPD)

Un assistant qui répond aux questions de **droit locatif français** et aide à rédiger les courriers courants (congé, relance de loyer, régularisation de charges) en s'appuyant sur les **textes de loi réels**, et en tournant **entièrement en local** : aucune donnée ne quitte la machine.

L'assistant **ne récite pas la loi de mémoire**. Il va la **chercher** dans un corpus de textes officiels (Legifrance), **cite sa source** (article + identifiant + date de vigueur), et **signale quand une information manque** plutôt que de l'inventer. La rédaction finale reste **relue et validée par un humain**.

---

> **Prototype métier, conservé comme trace de méthode.** C'est le second des deux RAG de domaine réglés à la main (le premier : [rag-droit-travail](https://github.com/philippe-montaclair/rag-droit-travail)). Le moteur généralisé qui en est issu — profils assemblables, chaîne de mesure intégrée — est [**createur-rag**](https://github.com/philippe-montaclair/createur-rag). Ce dépôt n'est plus développé : il montre comment les réglages ont été trouvés, et pourquoi ils ne se transposent pas.

**En une minute**

| | |
|---|---|
| **Ce que c'est** | Un RAG de droit locatif français en IA locale, avec gabarits de courriers et un harnais à outils sous validation humaine. |
| **Pour qui** | Gestionnaires locatifs, petites agences, bailleurs — et, comme dépôt, quiconque veut voir comment un RAG se règle sur un métier. |
| **État** | **Prototype métier, plus développé.** Le moteur généralisé est [`createur-rag`](https://github.com/philippe-montaclair/createur-rag). |
| **Ce qui est mesuré** | 22 questions de droit locatif, rang du passage-cible avant/après chaque réglage. Reranking adopté (10/22 → 17/22 en rang 1), recherche hybride reverté (aucun gain démontré). |
| **Ce que ça ne fait pas** | **Aucune valeur juridique.** Les passages-cibles ont été désignés par l'auteur, pas par un juriste tiers ; cette validation reste à faire. |

## La démarche : régler le RAG *pour le métier*

Un système de questions-réponses sur documents (un « RAG ») n'est pas un produit générique qu'on installe tel quel. Sa qualité dépend d'une série de **réglages** — comment on découpe les textes, quel modèle on utilise pour la recherche, comment on reclasse les résultats — et **le bon réglage dépend des documents du métier visé**.

La méthode de ce projet est donc simple et stricte : pour chaque réglage, on **mesure** son effet sur un jeu de vraies questions du métier, et on **ne garde que ce qui prouve un gain**. Pas d'intuition, pas de réglage « parce que c'est à la mode ». Cette discipline de mesure est ce qui transforme une démo en outil tenable — et c'est le cœur de la prestation : **adapter le système aux documents et aux questions réelles d'un métier précis**, ici la gestion locative.

### Les réglages testés, et leur résultat mesuré

Mesure sur un jeu de **22 questions** de droit locatif ; pour chacune on vérifie si le passage-cible (« alinéa-or », défini à la main) est retrouvé, et **à quel rang**. Preuves datées dans `eval/resultats/`.

| Réglage testé | Rôle | Effet mesuré sur le droit locatif | Décision |
|---|---|---|---|
| **Découpage des textes** (chunking) | Granularité des passages | Un passage trop gros dilue le signal dans une moyenne de sujets → couper plus fin | **Adopté** |
| **Modèle d'embedding** | Qualité de la recherche sémantique | Embeddings français *Marsilia* (spécialisés FR) | **Adopté** |
| **Reranking** (cross-encoder) | Reclasser le panier de résultats | Rang 1 : **10/22 → 17/22** ; rang moyen : **2,14 → 1,43** (1 = parfait) | **Adopté** |
| **Profondeur du panier** (pool) | Combien de candidats avant reclassement | Réglé à 10 (compromis recall / bruit) | **Réglé** |
| **Recherche hybride** BM25 + RRF | Ajouter le mot-à-mot au sémantique | Recall **21/22 → 20/22**, rang 1 **17/22 → 16/22** : **dégrade** (le lexical fait remonter des distracteurs) | **Reverté** (conservé derrière `--hybrid`) |

Le reranking ne change pas le *recall* (il ne réordonne que ce qui est déjà dans le panier) mais améliore nettement le **classement** : c'est le levier décisif sur ce corpus.

### Une vraie trace de recherche, telle qu'enregistrée

Trois questions de la campagne du 19/06/2026 (`eval/resultats/eval_rerank_2026-06-19.md`), avant et après reranking. Le « rang » est la position du passage-cible — l'alinéa qui contient réellement la réponse, désigné à la main avant la mesure.

```
Q2  « Pour quels motifs le bailleur peut-il donner congé à l'échéance
     du bail ? »
     rang de l'alinéa-or   5  →  1        proximité bi-encodeur 0,70
                                          score cross-encodeur  0,96

Q4  « Que doit indiquer la lettre de congé pour reprise ? »
     rang de l'alinéa-or   3  →  1        proximité bi-encodeur 0,44
                                          score cross-encodeur  1,00

Q20 « À partir de quand et jusqu'à quand court la trêve hivernale
     des expulsions ? »
     rang de l'alinéa-or   2  →  3        proximité bi-encodeur 0,40
                                          score cross-encodeur  0,09
                                          ↑ le reranking dégrade ce cas

Q22 « Quels délais le juge peut-il accorder à l'occupant dont
     l'expulsion est ordonnée ? »
     alinéa-or  ABSENT du panier  →  ABSENT
     ↑ aucun reclassement ne rattrape un passage qui n'a pas été trouvé :
       le reranking ne change pas le recall, seulement l'ordre.
```

Bilan sur les 22 questions : alinéa-or en rang 1, **10/22 → 17/22** ; rang moyen **2,14 → 1,43**. Q20 et Q22 figurent dans le tableau complet au même titre que les autres — un réglage qui améliore l'ensemble dégrade toujours quelques cas, et les cacher rendrait le chiffre global invérifiable.

**Ce que ces chiffres ne disent pas.** 22 questions, c'est un échantillon petit : un écart d'une ou deux questions n'est pas un résultat. C'est pourquoi le passage de 21/22 à 20/22 sur la recherche hybride est traité ici comme *aucun gain démontré*, et non comme une dégradation prouvée. Les alinéas-or ont par ailleurs été désignés par la même personne qui a réglé le découpage : une validation par un juriste tiers reste à faire.

### Pourquoi « métier par métier », et pas un réglage universel

Le même travail a été mené sur un autre métier — le **droit du travail** ([`rag-droit-travail`](https://github.com/philippe-montaclair/rag-droit-travail)). Les réglages gagnants n'y sont **pas les mêmes** : sur le droit du travail, la reformulation de requête (HyDE) et un embedding plus lourd (e5-large) apportaient un gain ; ici, sur le droit locatif, **c'est le reranking qui paie, et l'hybride qui nuit**.

Une troisième mesure, plus tardive, va dans le même sens et contredit celle-ci en apparence : sur le corpus d'exemple de [`createur-rag`](https://github.com/philippe-montaclair/createur-rag) — sept notices d'atelier, soit quatorze passages — **le reranking n'apporte rien** au-delà du bruit et coûte une à quatre secondes par question. Ce n'est pas une contradiction : un corpus de quatorze passages ne pose pas le problème que le reranking résout, puisqu'il n'y a presque rien à écarter. C'est la même leçon vue de l'autre bout — **un réglage n'est bon que sur le corpus où il a été mesuré**, et « le reranking marche » n'est pas une affirmation qui a un sens hors contexte.

C'est précisément la démonstration : **on ne copie pas les réglages d'un métier à l'autre, on les re-mesure.** Le revert de l'hybride n'est pas un échec — c'est la preuve que l'adaptation au métier se fait sur des chiffres, pas sur des recettes.

---

## Pour un décideur — ce que ça fait, concrètement

Un gestionnaire locatif, une petite agence ou un bailleur a des questions récurrentes : *quel préavis pour un congé pour vente ? sous quel délai restituer le dépôt de garantie ? quelles charges sont récupérables ?* Y répondre suppose soit de connaître les textes par cœur, soit de les chercher — chronophage et faillible.

Cet assistant répond en français courant, **en citant l'article de loi exact** sur lequel il s'appuie, et **refuse de répondre** quand l'information n'est pas dans son corpus (plutôt que d'inventer une réponse plausible mais fausse). Tout tourne **chez l'utilisateur** : les données des locataires et bailleurs ne partent nulle part.

---

## Les trois briques

1. **Le savoir — RAG.** Corpus de 14 textes (loi 89-462, décrets 1987, code civil, CPCE…) découpé, encodé (*Marsilia* FR), stocké dans ChromaDB ; à chaque question, recherche + reranking + **citation de la source**.
2. **Le faire — skills `.md`.** Gabarits de courriers à trous (`{date}`, `{loyer}`…) que le modèle remplit **sans inventer** : valeurs manquantes marquées `[À COMPLÉTER]`. Cadrer un petit modèle local par un gabarit serré le fiabilise là où la prose libre dérive.
3. **La confiance — IA locale + validation humaine.** Modèle (qwen3:8b via Ollama) et index sur la machine de l'utilisateur. Un petit harnais à outils exécute les actions fichiers **sous contrôle** (validation `[o/N]`, périmètre confiné, journal horodaté).

> **Sur le mot « agentique ».** Soyons exacts : le cœur de ce dépôt est un **RAG**, c'est-à-dire une chaîne d'étapes fixe (chercher → reclasser → générer). Ce n'est *pas* un agent : le modèle ne décide pas du déroulé, il remplit des cases câblées d'avance. Le seul élément réellement agentique est le harnais (`harnais_faire/`) — **un agent à outils mono-tâche, avec mémoire et validation humaine** : embryon d'agentique, pas un agent autonome. L'orchestration autonome (un agent qui qualifie une situation, choisit ses outils et enchaîne les étapes seul, sous gates humains) est le chantier du **dépôt suivant**, pas de celui-ci.

---

## Pourquoi local (RGPD)

Le RGPD n'interdit pas le cloud — il l'autorise sous conditions. Mais faire tourner le modèle et l'index **chez l'utilisateur** supprime le transfert de données personnelles, donc le risque et une partie de la charge de conformité. Pour des métiers soumis au secret professionnel ou à la confidentialité, c'est une **exigence métier traduite en architecture**, pas un argument marketing.

---

## Mise en route

```bash
# 1. Environnement
pip install -r requirements.txt
# Côté modèles : Ollama + un embedding français (Marsilia) et qwen3:8b

# 2. Construire le corpus depuis les textes bruts (collés depuis Legifrance)
python scripts/texte_vers_corpus.py corpus_droit_locatif/sources_txt/loi_89-462_art15.txt \
    --id loi_89-462_art15 --titre "Loi 89-462 - Art. 15" --type loi --annee 1989 \
    --url "https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000047900030/"

# 3. Indexer
python scripts/build_index.py

# 4. Interroger
python scripts/retrieve.py "quel préavis pour un congé pour vente ?"

# 5. Mesurer (recherche + reranking)
python eval/eval_rerank.py            # baseline sémantique
python eval/eval_rerank.py --hybrid   # variante hybride BM25+RRF (testée, non retenue)
```

---

## Structure

```
assistant-gestion-locative/
├── corpus_droit_locatif/
│   ├── sources_txt/        textes bruts collés depuis Legifrance
│   ├── raw/                corpus JSON (généré par texte_vers_corpus.py)
│   ├── corpus_manifest.json   liste bornée des textes, version EN VIGUEUR + LEGIARTI daté
│   └── corpus_a_rassembler.md  guide de collecte
├── scripts/
│   ├── texte_vers_corpus.py    texte brut -> JSON de corpus
│   ├── build_index.py          corpus -> embeddings -> ChromaDB
│   ├── retrieve.py             question -> passages + sources
│   └── hybride.py              recherche hybride BM25+RRF (expérimentale, flag --hybrid)
├── eval/
│   ├── eval_locatif.py         éval recherche seule (bi-encodeur)
│   ├── eval_rerank.py          éval + reranking (cross-encoder)
│   └── resultats/              preuves datées de chaque mesure
├── skills/                 gabarits de courriers à trous (.md)
├── harnais_faire/          harnais à outils local — agent mono-tâche (brique « faire »)
└── requirements.txt
```

## Traçabilité du corpus

Chaque texte est une **version EN VIGUEUR vérifiée à la source**, avec son identifiant `LEGIARTI` et sa date de début de vigueur notés dans `corpus_manifest.json`. On sait *quelle* version de la loi a répondu — et on peut la mettre à jour. C'est ce qui sépare une démo d'un outil maintenable.

## Limites assumées

Mieux vaut les nommer que les masquer — c'est une exigence du métier visé.

**Corpus volontairement petit.** 14 textes, c'est une *liste de courses bornée*, pas une couverture exhaustive du droit locatif. C'est un choix : on préfère un corpus restreint mais entièrement vérifié et daté à un corpus large mais incertain. La conséquence est assumée : sur une question dont le texte n'est pas dans le corpus, le bon comportement est **de refuser**, pas d'inventer. Élargir la couverture est un travail mesuré (chaque ajout peut introduire des distracteurs — on le constate, on ne le suppose pas).

**Surapprentissage : le risque est connu, et évité.** Régler le système jusqu'à ce qu'il retrouve un petit jeu de réponses pré-définies, puis se féliciter sur ce même jeu, n'aurait aucune valeur. Trois garde-fous l'empêchent ici : (1) le corrigé (« alinéa-or ») est défini par un humain, **en dehors du modèle** — la vérité est externe, pas auto-confirmée ; (2) on mesure la **présence et le rang du bon texte de loi**, jamais la ressemblance de la prose du modèle à une réponse attendue — donc une réponse fluide mais fausse n'est pas récompensée ; (3) on garde la discipline dev/test (régler sur un jeu, rapporter sur un autre) éprouvée sur le dépôt précédent. La parade au petit échantillon reste de **faire grossir le jeu de questions** et de tenir un test à l'écart.

**Un dépôt d'apprentissage, en progression.** Ce projet n'est pas vendu comme un produit fini : c'est une étape qui **démontre une méthode** et un progrès net par rapport au premier dépôt ([`rag-droit-travail`](https://github.com/philippe-montaclair/rag-droit-travail)) — ajout du reranking mesuré, traçabilité EN VIGUEUR du corpus (LEGIARTI daté), expériences réfutées et assumées (l'hybride), et amorce de la brique « faire ». La marche suivante est documentée : étage aval de l'éval (fidélité de la génération, cas « doit refuser ») et passage à une véritable orchestration agentique.

## Statut

Moteur RAG opérationnel ; corpus de 14 textes de droit locatif. Briques de rédaction (skills) et harnais à outils local prototypés et testés. Étage aval de l'évaluation (fidélité de la génération, cas « doit refuser ») à venir. Projet de démonstration et d'apprentissage — non destiné à un usage juridique en production sans supervision d'un professionnel du droit.

## Auteur

**Philippe Montaclair** — Consultant, vulgarisateur & accompagnateur en IA (RAG, agents, automatisation), IA locale RGPD.
Contact : [pierkymouss@mailo.com](mailto:pierkymouss@mailo.com) · Bretagne (35, 44, 56) et distanciel.

## Licence

[MIT](LICENSE). Les textes de loi du corpus proviennent de Legifrance (données publiques).
