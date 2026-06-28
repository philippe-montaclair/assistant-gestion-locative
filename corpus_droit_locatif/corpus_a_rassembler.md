# Corpus droit locatif — à rassembler

Le moteur RAG est prêt. Il manque **la matière** : les textes de loi. Tu les
récupères toi (tu es le juriste, tu garantis la **bonne version EN VIGUEUR**),
depuis **Legifrance** (source officielle). Le script `texte_vers_corpus.py` les
met en forme — tu n'écris aucun JSON à la main.

> **Liste de courses verrouillée** : `corpus_droit_locatif/corpus_manifest.json`
> **Où j'en suis** : `python scripts/etat_corpus.py` (dit ce qui est fait / à faire)

On n'aspire **pas** le dump T9 (extrait partiel, daté 2025-07-13, et il lui
manque les décrets de 1987). On va chercher, un par un, les textes de la liste.

## Méthode pour chaque texte — la version EN VIGUEUR, pas une autre
1. Ouvre le texte sur Legifrance (loi 89-462 = `LEGITEXT000006069108`, puis
   navigue à l'article ; ou recherche le décret par son numéro).
2. **Vérifie l'en-tête de version** : il doit afficher « **Version en vigueur au
   [date du jour]** ». Si tu vois une date de fin passée ou « version abrogée /
   modifiée », tu n'es PAS sur la bonne — change de version.
3. Copie **le LEGIARTI affiché dans l'URL** de cette version en vigueur (c'est
   lui qu'on met dans `--url`), et note sa **date de début de vigueur**.
4. Copie le **texte** de l'article (rien que le texte juridique).
5. Colle-le dans `corpus_droit_locatif/sources_txt/<id>.txt`
6. Transforme-le en corpus :
   `python scripts/texte_vers_corpus.py corpus_droit_locatif/sources_txt/<id>.txt --id <id> --titre "..." --type loi --annee AAAA --url "https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI.../"`
7. Mets à jour le `statut` du texte dans `corpus_manifest.json` (« à collecter »
   → « collecté ») + renseigne `version_retenue` et `url`.
8. Quand la salve est collectée : `python scripts/build_index.py`, puis
   `python eval/eval_locatif.py` pour **re-mesurer** (compare au fichier
   `eval/resultats/eval_2026-06-13.md`).

> ⚠ **Piège rencontré (session 12)** : la fiche visait au départ
> `LEGIARTI000042193498` pour l'art. 15 — c'était une **version périmée**. La
> bonne, en vigueur depuis 2023-07-29, est `LEGIARTI000047900030`. Toujours
> repartir de l'en-tête « en vigueur au [aujourd'hui] ».

## Salve à collecter (ordre de priorité)
L'art. 15 est **déjà fait**. Reste, par priorité (cf. manifeste) :

| prio | id | sujet | où le trouver |
|---|---|---|---|
| 2 | `loi_89-462_art17` | fixation / évolution du loyer | loi 89-462, art. 17, version en vigueur |
| 2 | `loi_89-462_art22` | dépôt de garantie (montant, délai de restitution) | loi 89-462, art. 22, version en vigueur |
| 2 | `loi_89-462_art23` | charges récupérables (principe, régularisation) | loi 89-462, art. 23, version en vigueur |
| 3 | `decret_87-712` | réparations locatives à la charge du locataire | **absent du T9** → Legifrance, décret 87-712 du 26/08/1987 |
| 3 | `decret_87-713` | liste des charges récupérables | **absent du T9** → Legifrance, décret 87-713 du 26/08/1987 |

> Ces identifiants et intitulés sont des **repères de collecte**. Le texte
> juridique exact, c'est toi qui le colles depuis Legifrance — je ne le recopie
> pas de mémoire (règle anti-hallucination du projet).

## Ensuite (plus tard, pour enrichir)
- Loi 89-462 art. 3 (contenu du contrat), art. 6 (décence / obligations du
  bailleur), art. 7 (obligations du locataire).
- Décret 2002-120 (logement décent), décret 2015-587 (modèles types de bail).
- Quelques arrêts marquants (`type_doc = jurisprudence`) une fois la base solide.

## Pourquoi ça relie tout
Une fois ces textes indexés, « quel délai pour restituer le dépôt de garantie ? »
remontera l'art. 22 **avec sa source** — et le skill correspondant pourra citer
l'article au lieu d'un « à vérifier ». C'est le moment où le *savoir* (RAG) et le
*faire* (skill) se rejoignent. Et chaque ajout de texte = une nouvelle mesure
d'éval à comparer : tu vois la fiabilité **monter, chiffres à l'appui**.
