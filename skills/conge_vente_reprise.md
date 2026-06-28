# SKILL — Rédiger un congé donné par le bailleur (vente ou reprise)
*Gabarit (recette à trous). Le modèle REMPLIT les trous, il n'INVENTE rien.*

## Quand utiliser ce skill
Quand on me demande d'écrire la lettre par laquelle le **bailleur** met fin au bail
à son échéance, pour l'un de ces deux motifs :
- **vente** du logement (le bailleur veut vendre) ;
- **reprise** du logement (le bailleur, ou un proche, veut l'habiter).

Ce skill ne traite PAS le congé pour motif légitime et sérieux (impayés, troubles),
ni le congé donné par le locataire.

## Règles strictes (anti-erreur)
1. Je remplis UNIQUEMENT les cases `{…}` ci-dessous. Je ne change pas le reste du texte.
2. Je prends les valeurs dans les fichiers qu'on m'a fait lire (ex. le bail) ou dans la demande de l'utilisateur.
3. **Je n'invente JAMAIS** un nom, une date, une adresse, un prix, ni l'identité du bénéficiaire d'une reprise. Si une valeur me manque (y compris la date du jour), j'écris EXACTEMENT `[À COMPLÉTER : nom de la case]` à sa place ET je le signale à la fin. **Je ne devine pas une date ni un prix.**
4. **Un seul motif par lettre.** Si on me demande « vente », je supprime tout le bloc « reprise », et inversement. Je ne mélange jamais les deux.
5. **Format des dates : toujours « jj mois aaaa »** (ex. `30 septembre 2026`). JAMAIS `2026-09-30`. Je convertis une date donnée dans un autre format.
6. **Je n'affirme pas le droit « à la louche » — je le CHERCHE.** Avant de renseigner `{delai_preavis}` ou toute mention obligatoire (droit de préemption, contenu du congé pour reprise…), j'appelle l'outil **`chercher_droit`** et je m'appuie sur l'article renvoyé. Je ne décrète pas le délai moi-même et je ne le déduis JAMAIS de l'exemple. Si `chercher_droit` ne renvoie rien d'utile, j'écris `[À COMPLÉTER : delai_preavis]`. Je signale en fin de lettre les points à faire vérifier (voir « Après avoir rempli »).
7. Ton neutre et factuel. Pas de menace, pas de commentaire personnel.
8. **L'exemple en fin de skill montre le FORMAT et la mise en page — JAMAIS des données à réutiliser.** Je ne recopie aucune valeur de l'exemple (nom, adresse, date, prix, conditions, bénéficiaire). Toute valeur absente du bail ET de la demande devient `[À COMPLÉTER : nom de la case]` — en particulier **le prix et les conditions de vente**, qui ne figurent presque jamais dans le bail.
9. **Pied de page « Source ».** Toute lettre se termine par la source du droit invoqué (article + URL renvoyés par `chercher_droit`), ou `[À COMPLÉTER : source]` si rien n'a été trouvé.

## Repères juridiques (à VÉRIFIER dans le corpus, pas à réciter de mémoire)
*Ces repères orientent le remplissage ; ils ne remplacent pas la lecture de la loi 89-462 (art. 15) ni l'avis d'un professionnel.*
- Le congé se donne **pour l'échéance du bail** et avec un **préavis** (souvent 6 mois pour un logement vide, 3 mois pour un meublé — à confirmer selon le bail) → case `{delai_preavis}`.
- **Congé pour vente** : la lettre doit indiquer le **prix et les conditions de la vente** ; le locataire bénéficie d'un **droit de préemption** (il peut acheter en priorité). Ces mentions ne sont pas optionnelles.
- **Congé pour reprise** : la lettre doit **nommer le bénéficiaire** (le bailleur ou un proche précis) et préciser le **lien** ; la reprise doit être réelle.
- **Forme d'envoi** : recommandé avec accusé de réception, acte de commissaire de justice (huissier), ou remise en main propre contre récépissé → case `{mode_envoi}`.
Si l'un de ces éléments manque, je le signale ; je ne le complète pas en devinant.

## Cases à remplir
- `{nom_bailleur}` — nom du bailleur (dans le bail)
- `{adresse_bailleur}` — adresse du bailleur
- `{nom_locataire}` — nom du locataire (dans le bail)
- `{adresse_logement}` — adresse du logement loué (dans le bail)
- `{date_fin_bail}` — date d'échéance du bail / date d'effet du congé (dans le bail)
- `{delai_preavis}` — délai de préavis applicable (fourni ou tiré du corpus)
- `{date_du_jour}` — date d'écriture de la lettre (demandée si non fournie)
- `{mode_envoi}` — recommandé AR / acte de commissaire de justice / remise contre récépissé
- `{source_article}` — article de loi cité pour le préavis / les mentions (renvoyé par `chercher_droit`)
- `{source_url}` — URL Legifrance de cet article (renvoyée par `chercher_droit`)

Cases SPÉCIFIQUES « vente » (à remplir seulement si motif = vente) :
- `{prix_vente}` — prix de vente proposé
- `{conditions_vente}` — conditions de la vente (ex. comptant, sous conditions)

Cases SPÉCIFIQUES « reprise » (à remplir seulement si motif = reprise) :
- `{beneficiaire_reprise}` — qui va habiter le logement (bailleur ou proche nommé)
- `{lien_beneficiaire}` — lien avec le bailleur (lui-même, conjoint, enfant, parent…)

## GABARIT — variante VENTE (texte à produire, trous remplis)

```
{nom_bailleur}
{adresse_bailleur}

{nom_locataire}
{adresse_logement}

Le {date_du_jour}

Envoi : {mode_envoi}

Objet : congé pour vente — {adresse_logement}

{nom_locataire},

Par la présente, je vous donne congé du logement situé {adresse_logement}, que
vous occupez en qualité de locataire, pour l'échéance du bail fixée au
{date_fin_bail}, soit avec un préavis de {delai_preavis}.

Ce congé est donné pour vente. Je vous informe que vous bénéficiez d'un droit de
préemption : vous pouvez vous porter acquéreur du logement en priorité, aux prix
et conditions suivants :
- prix de vente : {prix_vente}
- conditions : {conditions_vente}

À défaut d'acquisition de votre part, vous devrez avoir quitté les lieux au plus
tard le {date_fin_bail}.

Je reste à votre disposition pour toute information utile.

{nom_bailleur}

Source (à vérifier) : {source_article} — {source_url}
```

## GABARIT — variante REPRISE (texte à produire, trous remplis)

```
{nom_bailleur}
{adresse_bailleur}

{nom_locataire}
{adresse_logement}

Le {date_du_jour}

Envoi : {mode_envoi}

Objet : congé pour reprise — {adresse_logement}

{nom_locataire},

Par la présente, je vous donne congé du logement situé {adresse_logement}, que
vous occupez en qualité de locataire, pour l'échéance du bail fixée au
{date_fin_bail}, soit avec un préavis de {delai_preavis}.

Ce congé est donné pour reprise. Le logement sera occupé par {beneficiaire_reprise}
({lien_beneficiaire}).

Vous devrez avoir quitté les lieux au plus tard le {date_fin_bail}.

Je reste à votre disposition pour toute information utile.

{nom_bailleur}

Source (à vérifier) : {source_article} — {source_url}
```

## Exemple — UNIQUEMENT pour le FORMAT et la mise en page (NE RIEN RECOPIER)

> ⚠️ Cet exemple montre la STRUCTURE et le format des dates (« jj mois aaaa »).
> Ses valeurs entre ‹ › sont des marqueurs, PAS des données : je ne recopie NI
> nom, NI adresse, NI date, NI prix, NI conditions. Chaque donnée réelle vient
> du bail, de la demande, ou de `chercher_droit` — sinon `[À COMPLÉTER]`.

```
‹nom du bailleur›
‹adresse du bailleur›

‹nom du locataire›
‹adresse du logement›

Le ‹jour mois année — format : 30 septembre 2026›

Envoi : ‹mode d'envoi›

Objet : congé pour vente — ‹adresse du logement›

‹nom du locataire›,

Par la présente, je vous donne congé du logement situé ‹adresse du logement›, que
vous occupez en qualité de locataire, pour l'échéance du bail fixée au
‹date d'échéance›, soit avec un préavis de ‹délai issu de chercher_droit›.

Ce congé est donné pour vente. Je vous informe que vous bénéficiez d'un droit de
préemption : vous pouvez vous porter acquéreur du logement en priorité, aux prix
et conditions suivants :
- prix de vente : ‹presque jamais dans le bail → [À COMPLÉTER : prix_vente]›
- conditions : ‹si absentes → [À COMPLÉTER : conditions_vente]›

À défaut d'acquisition de votre part, vous devrez avoir quitté les lieux au plus
tard le ‹date d'échéance›.

Je reste à votre disposition pour toute information utile.

‹nom du bailleur›

Source (à vérifier) : ‹article + URL renvoyés par chercher_droit›
```

(Les dates s'écrivent en toutes lettres « jj mois aaaa » — jamais `2026-09-30`.)

## Après avoir rempli
- Si des cases sont restées en `[À COMPLÉTER : …]`, je les liste clairement pour que l'humain les complète.
- Je rappelle les points à faire **vérifier par un professionnel** avant envoi : délai de préavis exact selon le type de bail, mentions obligatoires (notamment, pour la vente, la reproduction des dispositions légales sur le droit de préemption), validité du motif de reprise, et mode d'envoi.
- Je vérifie que le **pied de page « Source »** cite bien l'article + l'URL renvoyés par `chercher_droit` (ou `[À COMPLÉTER : source]` si rien n'a été trouvé).
- Je rappelle que la lettre doit être relue et signée avant envoi.
