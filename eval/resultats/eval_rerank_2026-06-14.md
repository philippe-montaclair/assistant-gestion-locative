# Reranking mesuré — RAG droit locatif — 2026-06-14 21:17

- Collection : `droit_locatif_v1`
- Modèle de reranking : `antoinelouis/crossencoder-camembert-base-mmarcoFR`
- Profondeur du panier (pool) : 10
- Comparaison AVANT (bi-encodeur Marsilia) -> APRÈS (cross-encoder), même panier.

## Bilan agrégé

- Alinéa-or présent dans le panier : **11/11** (borne haute du rerank)
- Alinéa-or en rang 1 : **4/11 -> 9/11**
- Rang moyen de l'alinéa-or : **2.36 -> 1.27** (1 = parfait)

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
| Q9 | 4 | 1 | 0.26 | 0.34 |
| Q10 | 4 | 3 | 0.36 | 0.69 |
| Q11 | 1 | 1 | 0.50 | 0.99 |

> Référence recherche seule (top_k=4, 2026-06-13) : présent 4/5,
> rang 1 = 1/5, rang moyen 2,00, proximité 0,61.
> Rappel (session 7) : les jauges sont aveugles à l'incomplétude du
> corpus ; la réponse-or (juriste) reste l'œil sur le trou.
