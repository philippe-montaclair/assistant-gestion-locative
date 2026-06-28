# Reranking mesuré — RAG droit locatif — 2026-06-19 01:42

- Collection : `droit_locatif_v1`
- Modèle de reranking : `antoinelouis/crossencoder-camembert-base-mmarcoFR`
- Profondeur du panier (pool) : 10
- Comparaison AVANT (bi-encodeur Marsilia) -> APRÈS (cross-encoder), même panier.

## Bilan agrégé

- Alinéa-or présent dans le panier : **21/22** (borne haute du rerank)
- Alinéa-or en rang 1 : **10/22 -> 17/22**
- Rang moyen de l'alinéa-or : **2.14 -> 1.43** (1 = parfait)

## Détail par question

| ID | Rang AVANT | Rang APRÈS | Proximité (bi-enc.) | Score rerank |
|----|-----------|-----------|---------------------|--------------|
| Q1 | 1 | 1 | 0.69 | 0.96 |
| Q2 | 5 | 1 | 0.70 | 0.96 |
| Q3 | 2 | 2 | 0.71 | 0.79 |
| Q4 | 3 | 1 | 0.44 | 1.00 |
| Q5 | 2 | 1 | 0.58 | 0.82 |
| Q6 | 2 | 1 | 0.54 | 0.81 |
| Q7 | 1 | 1 | 0.77 | 0.93 |
| Q8 | 1 | 1 | 0.74 | 0.99 |
| Q9 | 3 | 1 | 0.27 | 0.20 |
| Q10 | 4 | 3 | 0.36 | 0.69 |
| Q11 | 1 | 1 | 0.50 | 0.99 |
| Q12 | 1 | 1 | 0.46 | 0.90 |
| Q13 | 1 | 1 | 0.68 | 1.00 |
| Q14 | 1 | 1 | 0.41 | 0.99 |
| Q15 | 1 | 1 | 0.47 | 0.76 |
| Q16 | 8 | 5 | 0.51 | 0.25 |
| Q17 | 1 | 1 | 0.66 | 1.00 |
| Q18 | 1 | 1 | 0.59 | 0.87 |
| Q19 | 2 | 1 | 0.33 | 0.11 |
| Q20 | 2 | 3 | 0.40 | 0.09 |
| Q21 | 2 | 1 | 0.47 | 0.88 |
| Q22 | ABSENT | ABSENT | — | — |

> Référence recherche seule (top_k=4, 2026-06-13) : présent 4/5,
> rang 1 = 1/5, rang moyen 2,00, proximité 0,61.
> Rappel (session 7) : les jauges sont aveugles à l'incomplétude du
> corpus ; la réponse-or (juriste) reste l'œil sur le trou.
