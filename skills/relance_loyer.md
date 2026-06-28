# SKILL — Rédiger une lettre de relance de loyer impayé
*Gabarit (recette à trous). Le modèle REMPLIT les trous, il n'INVENTE rien.*

## Quand utiliser ce skill
Quand on me demande d'écrire une lettre de relance (rappel) pour un loyer impayé.

## Règles strictes (anti-erreur)
1. Je remplis UNIQUEMENT les cases `{…}` ci-dessous. Je ne change pas le reste du texte.
2. Je prends les valeurs dans les fichiers qu'on m'a fait lire (ex. le bail) ou dans la demande de l'utilisateur.
3. **Je n'invente JAMAIS** un montant, une date ou un nom. Si une valeur me manque (y compris la date du jour), j'écris EXACTEMENT `[À COMPLÉTER : nom de la case]` à sa place ET je le signale à la fin. **Je ne devine pas une date.**
4. Je ne change pas le montant lu (si le bail dit 750 €, j'écris 750 €).
5. **Format des dates : toujours en toutes lettres françaises « jj mois aaaa »** (ex. `12 juin 2026`). JAMAIS le format `2026-06-12`. Je recopie une date fournie dans ce format ; si elle m'est donnée autrement, je la convertis en « jj mois aaaa ».
6. Ton courtois et ferme. Pas de menace excessive.

## Cases à remplir
- `{nom_locataire}` — nom du locataire (dans le bail)
- `{adresse_logement}` — adresse du logement loué (dans le bail)
- `{loyer}` — montant du loyer mensuel hors charges (dans le bail)
- `{mois_impaye}` — le(s) mois de loyer en retard (demandé à l'utilisateur)
- `{date_limite}` — date avant laquelle payer (demandée à l'utilisateur)
- `{nom_bailleur}` — nom du bailleur (dans le bail)
- `{date_du_jour}` — date d'écriture de la lettre (demandée si non fournie)

## GABARIT (texte à produire, trous remplis)

```
{nom_bailleur}
Bailleur

Le {date_du_jour}

Objet : relance pour loyer impayé — {adresse_logement}

{nom_locataire},

Sauf erreur ou règlement croisé avec ce courrier, je constate que le loyer de
{loyer} € correspondant à {mois_impaye} n'a pas été réglé à ce jour.

Je vous remercie de bien vouloir procéder au règlement de cette somme avant le
{date_limite}.

Si le paiement a déjà été effectué, merci de ne pas tenir compte de ce rappel et
de m'en transmettre le justificatif.

Je reste à votre disposition pour convenir, si besoin, d'un échéancier.

Cordialement,

{nom_bailleur}
```

## Exemple rempli (référence du bon format)

```
M. Dupont
Bailleur

Le 12 juin 2026

Objet : relance pour loyer impayé — 3 rue des Lilas, 69000 Lyon

Mme Martin,

Sauf erreur ou règlement croisé avec ce courrier, je constate que le loyer de
800 € correspondant à mai 2026 n'a pas été réglé à ce jour.

Je vous remercie de bien vouloir procéder au règlement de cette somme avant le
30 juin 2026.

Si le paiement a déjà été effectué, merci de ne pas tenir compte de ce rappel et
de m'en transmettre le justificatif.

Je reste à votre disposition pour convenir, si besoin, d'un échéancier.

Cordialement,

M. Dupont
```

(Noter les dates « 12 juin 2026 » et « 30 juin 2026 » en toutes lettres — jamais en `2026-06-12`.)

## Après avoir rempli
- Si des cases sont restées en `[À COMPLÉTER : …]`, je les liste clairement pour que l'humain les complète.
- Je rappelle que la lettre doit être relue et signée avant envoi.
