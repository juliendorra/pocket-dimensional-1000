# Pocket Dimensional 1000

[Journal de développement depuis le premier prototype](DEVLOG.md) · [Documentation et notes techniques](docs/README.md)

Chasse photographique pour mobile et moteur C pour caméra JT5295. Le site fonctionne sans dépendance distante. Les plis de l’image suivent les contours du cliché.

[Caméra mobile](https://phasme-chasse-spectrale.juliendorra.chatgpt.site/) · [Atlas interactif des 237 espèces](https://phasme-chasse-spectrale.juliendorra.chatgpt.site/atlas/) · [Douze planches PDF](art/catalogue/Atlas-237.pdf) · [Silhouettes](art/catalogue/Silhouettes-237.pdf)

[Dépliant bilingue A4](web/kit/manual.pdf) · [Éditeur du dépliant](web/manual/README.md) · [Publicités](web/kit/ads.pdf) · [Boîte A3](web/kit/carton-A3.pdf) · [Atelier du reçu](lab/receipt/README.md)

Le dépliant décrit le produit fictif. Le jeu demande une confirmation avant l’impression.

## Démarrage et variantes matérielles

Les [observations sur la 211646](camera/vision211646/BOOT.md) décrivent les deux références de mémoire, le démarrage et le mode webcam sans carte.

## Mise à jour USB expérimentale

[Tester l’accès USB et charger un jeu](https://pd1000-update.juliendorra.chatgpt.site) · [Code et essais RC1](camera/vision211646/recovery/permanent/README.md) · [Notice technique](camera/vision211646/recovery/permanent/RC1.pdf)

Sur une caméra équipée de RC1, **WebUSB remplace uniquement l’application (étape 4)**. Choisissez un jeu du catalogue ou un fichier local `.pd2` de confiance. La mise à jour conserve le démarrage, le programme de récupération et les découvertes. Voir le [plan de la mémoire et la procédure en cas de coupure](camera/vision211646/recovery/permanent/README.md#what-webusb-replaces).

La première installation depuis le logiciel d’origine nécessite le lanceur Mac. Le propriétaire a confirmé [l’installation de RC1 et la mise à jour vers Hunt 2](camera/vision211646/recovery/PERMANENT.md#hardware-results-on-the-856015) sur une 211646 équipée de la mémoire `856015`. L’installateur refuse la variante `5E4015`. Cette opération reste expérimentale et peut rendre la caméra inutilisable.

## Mémoire interne expérimentale

Hunt enregistre les espèces découvertes dans [deux secteurs distincts](camera/vision211646/recovery/permanent/DISCOVERIES.md) sur la caméra convertie. Le [diagnostic V3](camera/vision211646/landscape/SETTINGS.md) a confirmé les empreintes du programme et la validité du bloc de réglages. L’[audit Mac en lecture seule](camera/vision211646/audit/) sauvegarde et compare les deux mégaoctets. Voir le [plan de récupération](camera/vision211646/landscape/RECOVERY.md) avant toute installation permanente.

## Version paysage pour la 211646

Le [nouveau programme en C](camera/vision211646/landscape/README.md) utilise le même moteur sans index que le simulateur public. Les couleurs de la photo influencent la famille et les proportions de l’être. Les contours de luminance déterminent son point d’attache. Le reçu de 736 × 384 points comporte une photo recadrée de 560 × 384 points, les deux profils de fréquence et le numéro de l’espèce. Les titres sont tournés de 90° à gauche. Les quatre mesures se lisent à droite. Le choix de langue se fait avec M. Le lancement temporaire en RAM reste possible sur Mac.

## Jouer

Ouvrir Pocket-Dimensional-1000.html dans un navigateur moderne ou servir web/ avec `python3 -m http.server 3000 --directory web`. Pour le flux caméra, utiliser HTTPS ou localhost et autoriser la vidéo. Le jeu demande la caméra arrière à l’ouverture. La caméra en direct est la seule source. Le bouton EN ou FR et la touche M permettent de changer de langue.

* Le réticule reste au centre. Viser un détail qui ressort sur les deux graphiques, par exemple une branche sur le ciel. Garder la cible au centre une seconde, jusqu’au signal vert. La barre sous le titre indique la progression.
* Appuyer sur le déclencheur, l’imprimante, « Capturer l’image » ou Espace. Les graphiques se figent et les quatre mesures apparaissent. La touche M du boîtier ou du clavier bascule entre français et anglais sans reprendre la photo.
* Confirmer le tirage avec le déclencheur, l’imprimante, « Imprimer le reçu » ou Espace. Pour abandonner, utiliser « Effacer », Retour sur le boîtier ou Échap. Après une minute sans confirmation, la prise est abandonnée.
* L’impression thermique du navigateur est simulée. La photo tramée pâlit en 60 secondes. Fermer le ticket le détruit. Le navigateur mémorise la langue et un indicateur par famille identifiée dès l’analyse, même si on efface ensuite le reçu. Effacer les données du site réinitialise ces indicateurs. Aucun envoi de photo.
* La vitesse réelle de décoloration du papier thermique dépend du papier, de la lumière et de la chaleur. Le jeu ne peut pas la programmer.

## Mesure et fabrication du tirage

Le plan de luminance de 320 × 240 pixels est analysé avant tout affichage du HUD. Dans un carré de 64 × 64, le détecteur additionne les valeurs absolues des différences centrées horizontales et verticales. Il compte les gradients d’au moins 38 et les blocs de 8 × 8 contenant au moins six de ces gradients. C’est une mesure de densité de hautes fréquences spatiales, sans FFT. Le graphique du bas mesure 100 bandes de trois colonnes et celui de droite 52 bandes de trois lignes. Chaque bande traverse les 64 pixels du réticule dans l’autre direction. Ses huit pixels centraux pèsent neuf fois chacun. Les graphiques ajustent leur échelle séparément avec un minimum de 96 sur 384. La mesure utilise toujours les valeurs brutes.

Dans le jeu web, la moyenne des bandes centrales doit atteindre 1,8 fois la moyenne extérieure sur chaque axe (minimum extérieur de 8). Le pourcentage affiché pondère le score initial selon le rapport le plus faible, de 0 à 100 % entre 1 et 1,8. Le verrouillage demande une seconde et se décharge deux fois plus vite en cas de perte. Le viseur agrandi conserve les 320 × 240 pixels. Les deux bandeaux et les 30 colonnes de droite laissent 290 × 158 pixels visibles pour la scène, soit 145 × 79 paires de composantes couleur en NV21. Le tirage garde tout le cadre. La palette bleue du viseur code la luminosité visible, sans mesure de température.

[Le simulateur public](https://phasme-chasse-spectrale.juliendorra.chatgpt.site/) déduit la forme de l’être du cliché en cours, sans index des lieux. Il mesure la lumière, les contrastes et les directions des contours à trois échelles en donnant plus de poids à la zone visée. Quatre valeurs pilotent la famille et les proportions de l’être. Les déformations suivent les contours du moment. Même après un redémarrage, une vue proche peut donc donner une silhouette familière. Un autre décor de texture similaire peut aussi l’abriter.

[La version de comparaison](https://phasme-chasse-spectrale.juliendorra.chatgpt.site/?engine=landmarks) conserve les repères de douze lieux en mémoire vive pour retrouver un être et son point d’attache. Éteindre le simulateur ou recharger la page efface ces repères. Les deux versions fonctionnent en local, sans GPS. Les portages matériels et les anciens outils du laboratoire gardent leur moteur de référence.

Il faut sept blocs actifs et un score de 32 ou plus. Les seuils internes 32, 55 et 82 séparent trois plages de texture. Ils devront être étalonnés avec le bruit et l’accentuation du vrai capteur.

Le nom de code apparaît à l’analyse. Chacune des 237 espèces possède son propre squelette, visible uniquement sur le tirage pendant une partie. Les articulations et les extrémités se fixent aux contrastes de la photo. Les reliefs déplacent les pixels de la scène, puis la trame thermique est appliquée. Les mesures et le viseur utilisent toujours l’image avant déformation.

Le calcul en C utilise des entiers et traite la photo par bandes de huit lignes. Les deux masques et les courbes demandent environ 16 Kio statiques supplémentaires, avec une seule exposition à la fois. Vérifier la mémoire et le temps de calcul sur la carte avant tout déploiement.

Le navigateur simule une tête de 384 points. Il tourne la photo, applique une diffusion serpentine à trois lignes de type Jarvis–Judice–Ninke, puis simule le recouvrement des points et la texture du papier. Le cadrage par défaut remplit la hauteur du reçu. L’atelier propose aussi le cadre 4:3 complet. Le profil de référence s’inspire du SDK Silvergear, avec une légère accentuation des contours et des paramètres optiques estimés à partir de tirages photographiés. Les niveaux de densité ne règlent pas la puissance du matériel. Le modèle utilisé par cette carte reste à confirmer.

Le ticket interprète les mesures sous la forme de quatre propriétés fictives. Elles sont reproductibles pour une même image et un même cadrage.

| Propriété | Calcul | Sens dans le jeu |
| --- | --- | --- |
| Ancrage terrestre | 100 × √(pixels de contour / 4 096) | Force du lien avec notre monde, en pourcentage |
| Dérive temporelle | 24 × (μ / 255 − 0,5) | Décalage de −12 à +12 secondes, du passé au futur |
| Pouls tachyonique | 2 × σ | Fréquence fictive de 0 à 255 Hz |
| Ubiquité | 1 + nombre de points d’ancrage détectés | Nombre de plans occupés simultanément |

μ et σ correspondent à la moyenne et à l’écart type des niveaux de gris avant déformation. La version 211646 utilise des calculs entiers et prépare un tirage en mémoire.

## Son

Le bouton haut-parleur active les sons dans le navigateur. Le rythme du signal se resserre quand la résonance augmente. Un battement entre deux fréquences annonce la présence. La capture produit un claquement suivi du bruit du papier. Le navigateur et le premier prototype C utilisent le même synthétiseur entier dans core/sound.h avec une seule voix mono en PCM 16 bits à 8 kHz, soit 6 400 octets pour le tampon de 400 ms.

Sur la caméra, le moteur réel assure le bruit du papier. Le chemin de lecture du SDK reste désactivé par défaut. Le pilote de référence écrit dans les registres 0x886c et 0x8874 également liés à la réinitialisation de l’écran sur la Vision. Vérifier le routage de l’amplificateur, les horloges, la coexistence avec le panneau, le budget mémoire et l’alimentation avant d’envisager PHASME_AUDIO=1. Les tests sur ordinateur vérifient les échantillons et les déclarations, sans exécuter le pilote physique.

## Boîte, livret et affiches

La page web/kit/index.html regroupe la maquette de la boîte, le livret A6 et les quatre affiches en français et anglais. Le gabarit carton-A3.pdf propose un prototype de 130 × 130 × 55 mm. Imprimer la première page en A3 à 100 %, contrôler la règle de 50 mm, essayer le pliage sur papier et vérifier le volume avec l’appareil et les deux rouleaux avant de passer au carton. La page 2 est le visuel sans le tracé de découpe. Pour reconstruire les PDF, utiliser Python 3, ReportLab et les polices Liberation Sans aux chemins indiqués dans art/print.py, puis exécuter `python3 art/print.py`.

## Atelier de filaments

L’atelier est indépendant du jeu. Voir [les deux planches](lab/README.md) pour les 100 photos initiales et les 200 photos supplémentaires de 130 endroits. Le [comparateur de lieux](lab/recognition/README.md) propose 35 paires de vues réelles et deux moteurs de reconnaissance. Les images de test ne sont pas incluses dans les sources.

## Reproduire les tests

* `make test` avec un compilateur C11. Vérifie les relevés des sept touches, la détection et la palette et les limites des déformations.
* `make -B simulator ZIG=/chemin/vers/zig` recompile web/zone.wasm et web/landmarks.wasm avec Zig 0.14.1. La cible web/hunt.wasm permet de reconstruire la référence historique.
* `node lab/test-resonance.cjs` vérifie les deux analyseurs, les seuils, le délai et la conservation des pixels source.
* `node lab/test-zone.cjs` vérifie le tirage après redémarrage. `node lab/test-return.cjs landmarks.wasm` teste le moteur de comparaison. [Protocole et résultats](lab/recognition/README.md#single-image-generation).
* `python3 package.py` produit la page autonome et l’archive dans le répertoire parent.
* La version à filaments a été vérifiée avec une source synthétique sous Node, les tests C. Aucun essai physique.

## Vision instantanée Action 3222538 · carte 211646

Le [port dédié à cette carte](camera/vision211646/README.md) utilise le dépôt de Jonathan Perret. La version expérimentale **Survey** utilise les deux capteurs et peut activer la tête thermique et le moteur. En présence d’une anomalie, maintenir SHUTTER ou PRINT une seconde confirme un tirage de 384 × 48 points. Seul l’émulateur a servi à tester ce port. La tension de la batterie reste inconnue.

Les deux versions antérieures partagent le tirage virtuel, l’une avec une image injectée dans l’émulateur, l’autre avec le pilote expérimental du capteur 0. Le tirage fait 384 × 672 points. SHUTTER ou PRINT prépare les pixels dans la RAM. La tête et le moteur restent éteints. Aucun essai physique n’a été réalisé.

Avec Python, Pillow et un compilateur C, on peut aussi traiter une copie de photo sur ordinateur. Le JPEG de sortie est destiné à un essai avec le menu d’impression du firmware d’origine. Sa reconnaissance par l’appareil reste à vérifier.

```sh
python3 camera/vision211646/test.py
python3 camera/vision211646/stock.py original.jpg recu.jpg --fr
```

### Historique du premier prototype sur le SDK Silvergear

**Ne flasher aucun des profils publics de référence sur la 3222538. Aucun binaire pour cet appareil n’est inclus.** Le rapport décrit un NV3030B, une NOR 5e4015 et PA7 comme LED. Le [port Doom](https://github.com/matu6968/Action_Digital_Kids_Camera_DOOM) décrit la Vision 3216907 à écran ILI9225G et la Silvergear 3222882 à écran ST7789. Le [SDK examiné](https://github.com/matu6968/appotech-sdk/tree/9d2445caa5373ccbdcdfd69f813b705e9a3f2b78) utilise PA7 pour le papier sur la Silvergear. Les signaux de puissance, de chauffe et du moteur de cette dernière ne sont pas transposables à partir du seul nom du SoC.

camera/main.c utilise les API réelles de prévisualisation, capture brute, suspension du capteur et soumission d’une photo du SDK. La cible visée a une image logique 320 × 240. Le réticule est fixe, déplacer la caméra. SHUTTER ou PRINT capture et imprime. BACK annule ou acquitte une erreur, POWER demande l’arrêt. M bascule entre français et anglais. Le port suppose une photo NV21 640 × 480 et une sortie de référence de 384 × 512 points. Ces formats sont à confirmer pour la Vision. Le tampon photo sous-jacent du SDK épinglé est modifiable après arrêt du capteur. Aucun appel de prévisualisation ne se produit pendant le travail de l’imprimante. Ne pas réutiliser cette hypothèse avec un autre SDK sans vérifier la propriété des tampons.

Pour tester les appels sur ordinateur avec les déclarations du SDK et des périphériques factices, depuis ce répertoire :

```sh
git clone https://github.com/matu6968/appotech-sdk.git ../appotech-sdk
git -C ../appotech-sdk checkout 9d2445caa5373ccbdcdfd69f813b705e9a3f2b78
make check-sdk SDK=../appotech-sdk
```

Le test utilise les en-têtes Silvergear uniquement pour valider l’API. Il vérifie l’absence de capture sur image uniforme, la suspension avant impression, le contenu de la copie et l’intégrité du viseur. Il ne valide ni une édition de liens OpenRISC ni le matériel.

## Caméra de terrain privée

La [caméra de test](field/README.md) applique les deux moteurs à la même prise de vue. On peut comparer leurs tirages, corriger la suggestion de lieu issue du GPS et de l’heure, puis envoyer les photos et mesures aux archives privées pour de futurs essais. Le jeu public ne collecte aucune de ces données.

## Licence

Le code et la documentation d’origine du projet sont publiés sous [licence MIT](LICENSE), © 2026 Julien Dorra.

**Tous les dumps de la caméra sont exclus**, y compris les copies intégrales ou partielles du micrologiciel d’usine, de la BootROM, de la mémoire flash et de la mémoire vive. Le projet n’accorde aucun droit sur ces données. Les logiciels et ressources de tiers conservent leurs licences et mentions d’origine.

## Shared 211646 build

The game pins [printer-cam-lib](https://github.com/juliendorra/printer-cam-lib) as a Git submodule. Start from a clean checkout with the upstream camera and OpenRISC toolchain available. Run these commands at the repository root.

```sh
git submodule update --init lib/printer-cam
python3 camera/vision211646/recovery/build.py "$VPC" "$PREFIX" --sensor
```

Install `camera/vision211646/out/sensor/hunt.pd2` through the [WebUSB catalogue](https://pd1000-update.juliendorra.chatgpt.site/). Hold POWER for 1.5 seconds and release to shut down while idle. Releasing early cancels. The separate RC1 updater still takes 3 seconds.
