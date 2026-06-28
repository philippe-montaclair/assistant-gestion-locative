# Reranking mesuré — RAG droit locatif — 2026-06-19 16:36

- Collection : `droit_locatif_v1`
- Mode recherche : **HYBRIDE BM25+RRF**
- Modèle de reranking : `antoinelouis/crossencoder-camembert-base-mmarcoFR`
- Profondeur du panier (pool) : 10
- Comparaison AVANT (bi-encodeur Marsilia) -> APRÈS (cross-encoder), même panier.

## Bilan agrégé

- Alinéa-or présent dans le panier : **20/22** (borne haute du rerank)
- Alinéa-or en rang 1 : **11/22 -> 16/22**
- Rang moyen de l'alinéa-or : **2.15 -> 1.30** (1 = parfait)

## Détail par question

| ID | Rang AVANT | Rang APRÈS | Proximité (bi-enc.) | Score rerank |
|----|-----------|-----------|---------------------|--------------|
| Q1 | 1 | 1 | 0.69 | 0.96 |
| Q2 | 5 | 1 | 0.70 | 0.96 |
| Q3 | 1 | 2 | 0.71 | 0.79 |
| Q4 | 2 | 1 | 0.44 | 1.00 |
| Q5 | 1 | 1 | 0.58 | 0.82 |
| Q6 | 1 | 1 | 0.54 | 0.81 |
| Q7 | 6 | 1 | 0.77 | 0.93 |
| Q8 | 1 | 1 | 0.74 | 0.99 |
| Q9 | 3 | 2 | 0.27 | 0.20 |
| Q10 | ABSENT | ABSENT | — | — |
| Q11 | 1 | 1 | 0.50 | 0.99 |
| Q12 | 1 | 1 | 0.46 | 0.90 |
| Q13 | 1 | 1 | 0.68 | 1.00 |
| Q14 | 3 | 1 | 0.41 | 0.99 |
| Q15 | 2 | 1 | 0.47 | 0.76 |
| Q16 | 7 | 4 | 0.51 | 0.25 |
| Q17 | 1 | 1 | 0.66 | 1.00 |
| Q18 | 1 | 1 | 0.59 | 0.87 |
| Q19 | 1 | 1 | 0.33 | 0.11 |
| Q20 | 2 | 2 | 0.40 | 0.09 |
| Q21 | 2 | 1 | 0.47 | 0.88 |
| Q22 | ABSENT | ABSENT | — | — |

> Référence recherche seule (top_k=4, 2026-06-13) : présent 4/5,
> rang 1 = 1/5, rang moyen 2,00, proximité 0,61.
> Rappel (session 7) : les jauges sont aveugles à l'incomplétude du
> corpus ; la réponse-or (juriste) reste l'œil sur le trou.
