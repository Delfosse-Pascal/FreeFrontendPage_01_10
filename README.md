# Front Gallery

<!-- bloc-github:debut -->
> 📦 **Dépôt GitHub de la collection « FreeFrontendPage_01_10 »** — fichiers texte uniquement ; les médias restent sur le site.

- 🌐 **Site en ligne** : <https://filedn.eu/llN3kr5vmyEBPIWCwFj3O6h/FreeFrontendPage_01_10/index.html>
- 💾 **En local** : copiez le dossier complet (avec les médias) et double-cliquez sur `index.html`.

## 📁 Contenu du dossier

| Dossier | Contenu (premier niveau) |
|---|---|
| racine | HTML : 1 · code : 2 · sous-dossiers (non versionnés) : 7 |
| `assets/` | code : 3 |
| `avatars/` | images : 208 |
| `demos/` | sous-dossiers (non versionnés) : 520 |
| `thumbs/` | images : 520 |
| `tools/` | code : 9 · autres : 1 · sous-dossiers (non versionnés) : 3 |
| `vendor/` | sous-dossiers (non versionnés) : 123 |
| `zips/` | archives : 506 |

## 🚫 Ce que ce dépôt GitHub contient (et ne contient pas)

- Seuls les **fichiers texte** (HTML, CSS, JS, JSON, Markdown, TXT, scripts) de la racine et des sous-dossiers directs sont versionnés, 10 Mo maximum par fichier.
- **Ne sont pas versionnés** : images, audio, vidéos, polices, curseurs, PDF et ebooks, archives, exécutables, ainsi que tous les sous-dossiers de 2e niveau et plus.
- Un clone du dépôt ne contient donc pas les médias : la consultation complète se fait en ligne ou avec une copie locale du dossier.
<!-- bloc-github:fin -->


Galerie locale des composants front-end (HTML, CSS, JavaScript) des pages 1 à 10 de FreeFrontend :
520 articles récupérés, 506 affichés (14 démos cassées retirées après tri visuel).
Chaque article a sa démo jouable, son code source et un ZIP autonome, sans connexion Internet.

## Lancer le site

1. Double-cliquer sur `lancer-site.bat` (ou lancer `python serve.py` dans ce dossier).
2. Le navigateur s'ouvre sur <http://localhost:8765>. Fermer la fenêtre noire pour arrêter.

Il faut Python 3. Un petit serveur local est indispensable : beaucoup de démos utilisent des
modules ES, que les navigateurs refusent d'exécuter quand on ouvre un fichier directement (`file://`).

## Fonctionnalités

- 52 articles par page, comme le site d'origine, sur 10 pages.
- Recherche (titre, description, auteur, librairie, points forts), filtre par techno et par niveau.
- Clic sur un article : démo en direct, onglets **HTML / CSS / JS**, boutons *Copier*, *ZIP*,
  *Nouvel onglet*.
- Thème clair / sombre (mémorisé), contraste vérifié WCAG AA dans les deux thèmes.
- Descriptions, points forts et niveaux traduits en français. Les titres et le code restent d'origine.

## Contenu du dossier

| Dossier / fichier | Rôle |
|---|---|
| `index.html`, `assets/` | le site (`data.js` = données des 520 articles) |
| `demos/<article>/` | une démo : `index.html` + `style.css` + `script.js` |
| `vendor/` | librairies, polices et images téléchargées, partagées entre les démos |
| `zips/<article>.zip` | démo autonome : ses fichiers + le `vendor/` nécessaire + un README |
| `thumbs/`, `avatars/` | vignettes et avatars repris des pages sauvegardées |
| `serve.py`, `lancer-site.bat` | serveur local |
| `tools/` | scripts de reconstruction et rapports |

## Reconstruire ou mettre à jour

Commandes à lancer depuis le dossier parent de `site/` (celui qui contient les `FreeFrontendPageXX.html`) :

```bash
python -I site/tools/extract.py
```
Relit les 10 pages sauvegardées et produit `tools/articles.json`, puis copie vignettes et avatars.

```bash
python -I site/tools/fetch.py
```
Télécharge les démos manquantes et leurs ressources. Reprend là où il s'est arrêté ;
`--force` refait toutes les démos. Les pages CodePen (`tools/raw/`) et les ressources (`tools/cache.json`)
déjà téléchargées sont réutilisées : une reconstruction complète se fait alors sans Internet.

```bash
python -I site/tools/build.py
```
Régénère `assets/data.js`, les ZIP et `tools/report.json`, en appliquant les traductions de `tools/i18n/`.

```bash
python -I site/tools/check_contrast.py
```
Contrôle le contraste des couleurs du thème clair et du thème sombre.

### Traductions

`tools/i18n/src-pXX-YY.json` contient le texte anglais d'origine, `tools/i18n/fr-pXX-YY.json`
la version française. Pour vérifier un fichier après modification :

```bash
python -I site/tools/i18n/check.py site/tools/i18n/src-p01-02.json site/tools/i18n/fr-p01-02.json
```

Si une traduction modifie un bout de code (texte entre backticks), `build.py` garde la version
anglaise de cet article et le signale dans `tools/report.json` (`untranslated`).

## Comment les démos sont récupérées

- **Pens CodePen** : vue publique `cdpn.io/<auteur>/fullpage/<id>`, qui contient le résultat compilé
  (SCSS, Babel, Pug déjà convertis). Le code est séparé en `style.css` et `script.js`.
- **Démos natives FreeFrontend** : reconstruites à partir du code inclus dans les pages sauvegardées.
- Toutes les URL de ressources (CDN, esm.sh, Google Fonts, images…) sont téléchargées dans `vendor/`
  et réécrites en chemins relatifs, y compris les imports entre modules ES.
- Une pen utilisée comme ressource par une autre (`codepen.io/<auteur>/pen/<id>.css` ou `.js`)
  est récupérée de la même façon, via sa vue publique.
- La protection anti-boucle infinie de CodePen est remplacée par une version vide, et les kits
  Font Awesome (liés au domaine de leur auteur) par Font Awesome Free.
- Les attributs `integrity` (SRI) sont retirés : les copies locales sont réécrites, leur empreinte change.
- Les plugins GSAP « trial » de CodePen (`…/16327/DrawSVGPlugin3.min.js`, etc.) redirigent vers gsap.com
  hors de codepen.io : ils sont remplacés par la version officielle gratuite `gsap@3.13.0`.
- Les URL sans protocole (`//cdnjs…`) sont passées en `https://` pour être copiées en local.

## Démos cassées et partielles

Les démos qui remontaient des erreurs ont été comparées une à une à leur vignette d'origine.
Le résultat est dans `tools/triage.json` :

- `cassee` : la démo ne fonctionne pas (page vide, effet absent). Elle est retirée de la galerie et
  son ZIP supprimé. Ses fichiers restent dans `demos/` : retirer sa ligne puis relancer `build.py` la remet.
- `partielle` : l'effet fonctionne mais un élément manque (image supprimée chez l'auteur, styles
  d'une pen privée…). La carte porte un badge **Partielle** et la raison s'affiche dans la fenêtre de démo.
- `internet` : la démo marche avec une connexion mais perd du contenu sans (API en direct, photos
  hébergées ailleurs, vidéo YouTube, fichiers chargés par le code au moment de l'exécution). Badge **Internet**.
  Ce tri a été fait en simulant le mode hors ligne (toute requête externe bloquée).

## Limites

`tools/report.json` liste ce qui n'a pas pu être rendu 100 % local :

- `demos_missing` : démos non récupérées (pen supprimée ou privée).
- `demos_with_remote_urls` : démos qui pointent encore vers Internet. Ce sont souvent des
  ressources mortes chez l'auteur (elles sont aussi cassées en ligne), des URL construites
  pendant l'exécution du code (polices chargées par script, images choisies dynamiquement),
  ou des vidéos intégrées (YouTube, Vimeo).
- `failed_urls` : chaque ressource en échec avec son erreur.
- `excluded_broken` / `partial` / `needs_internet` : résultat du tri visuel, avec la raison.

Les icônes Font Awesome **Pro** d'un kit restent vides : seule la version Free est disponible.

## Crédits

Le code de chaque démo appartient à son auteur (nom sur chaque carte, lien d'origine dans le README de chaque ZIP).
Copie locale à usage personnel.
