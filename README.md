# Pocket Dimensional 1000

[Journal de développement depuis le premier prototype](DEVLOG.md)

Chasse photographique pour mobile et moteur C pour caméra JT5295. Le site fonctionne sans dépendance distante. Les filaments sont calculés à partir des contours de chaque cliché.

## Jouer

Ouvrir Pocket-Dimensional-1000.html dans un navigateur moderne ou servir web/ avec `python3 -m http.server 3000 --directory web`. Pour le flux caméra, utiliser HTTPS ou localhost et autoriser la vidéo. Le jeu demande la caméra arrière à l’ouverture. La caméra en direct est la seule source. Le bouton EN ou FR et la touche M permettent de changer de langue.

* Déplacer le réticule au toucher, à la souris ou avec les flèches. Chercher différents niveaux de détail. Le zoom change l’échelle des contours analysés.
* Au signal vert, appuyer sur le bouton du dessus, Capturer l’image, l’imprimante ou Espace. Aucun tirage en l’absence de signal.
* L’impression thermique du navigateur est simulée. La photo tramée pâlit en 60 secondes. Fermer le ticket le détruit. Seule la langue choisie est mémorisée dans le navigateur. Aucun envoi de photo.
* La vitesse réelle de décoloration du papier thermique dépend du papier, de la lumière et de la chaleur. Le jeu ne peut pas la programmer.

## Mesure et fabrication du tirage

Le plan de luminance de 320 × 240 pixels est analysé avant tout affichage du HUD. Dans un carré de 64 × 64, le détecteur additionne les valeurs absolues des différences centrées horizontales et verticales. Il compte les gradients d’au moins 38 et les blocs de 8 × 8 contenant au moins six de ces gradients. C’est une mesure de densité de hautes fréquences spatiales, sans FFT. La résonance dimensionnelle affichée dans le viseur correspond au score de détection. Les 100 barres affichent la densité de détails sur une bande de 64 lignes. Le soulignement suit la zone mesurée. « Agrandir le viseur » conserve les 320 × 240 pixels de l’écran RGB565. La palette bleue du viseur code la luminosité visible, sans mesure de température.

À chaque capture, le moteur compare les contrastes locaux avec ceux des douze derniers lieux. Un léger déplacement ou changement de distance peut ainsi conserver le même être. Le bouton marche/arrêt du simulateur et le rechargement effacent cette mémoire. Aucun cliché ni coordonnée GPS n’y est stocké.

Il faut sept blocs actifs et un score de 32 ou plus. Les seuils internes 32, 55 et 82 séparent trois plages de texture. Ils devront être étalonnés avec le bruit et l’accentuation du vrai capteur.

Sur le tirage seulement, les gradients autour du réticule et 25 échantillons de la scène déterminent une famille parmi six et ses variations. Le moteur cherche des points d’ancrage sur les contours avant de modifier la photo. Il génère des faisceaux de courbes de Bézier, réfracte les pixels proches de chaque brin et renforce le contraste entre son cœur lumineux et son bord sombre. Les tons du fond sont rapprochés de 30 % du blanc du papier. Les mesures et le viseur utilisent toujours l’image avant déformation.

Le calcul en C utilise des entiers et traite la photo par bandes de huit lignes. Les deux masques et les courbes demandent environ 16 Kio statiques supplémentaires, avec une seule exposition à la fois. Vérifier la mémoire et le temps de calcul sur la carte avant tout déploiement.

Le navigateur simule une tête de 384 points. Il tourne la photo, applique une diffusion serpentine à trois lignes de type Jarvis–Judice–Ninke, puis simule le recouvrement des points et la texture du papier. Le reçu conserve le cadre 4:3 complet. Le profil de référence s’inspire du SDK Silvergear, avec une légère accentuation des contours et des paramètres optiques estimés à partir de tirages photographiés. Les niveaux de densité ne règlent pas la puissance du matériel. Le modèle utilisé par cette carte reste à confirmer.

Le ticket interprète les mesures sous la forme de quatre propriétés fictives. Elles sont reproductibles pour une même image et un même cadrage.

| Propriété | Calcul | Sens dans le jeu |
| --- | --- | --- |
| Ancrage terrestre | 100 × √(pixels de contour / 4 096) | Force du lien avec notre monde, en pourcentage |
| Dérive temporelle | 24 × (μ / 255 − 0,5) | Décalage de −12 à +12 secondes, du passé au futur |
| Pouls tachyonique | 2 × σ | Fréquence fictive de 0 à 255 Hz |
| Ubiquité | 1 + nombre de points d’ancrage détectés | Nombre de plans occupés simultanément |

μ et σ correspondent à la moyenne et à l’écart type des niveaux de gris avant déformation. Le port embarqué arrondit les valeurs pour sa police restreinte et confie la rotation et le rendu thermique au SDK.

## Son

Le bouton haut-parleur active les sons dans le navigateur. Le rythme du signal se resserre quand la résonance augmente. Un battement entre deux fréquences annonce la présence. La capture produit un claquement suivi du bruit du papier. Le navigateur et le port C utilisent le même synthétiseur entier dans core/sound.h avec une seule voix mono en PCM 16 bits à 8 kHz, soit 6 400 octets pour le tampon de 400 ms.

Sur la caméra, le moteur réel assure le bruit du papier. Le chemin de lecture du SDK reste désactivé par défaut. Le pilote de référence écrit dans les registres 0x886c et 0x8874 également liés à la réinitialisation de l’écran sur la Vision. Vérifier le routage de l’amplificateur, les horloges, la coexistence avec le panneau, le budget mémoire et l’alimentation avant d’envisager PHASME_AUDIO=1. Les tests sur ordinateur vérifient les échantillons et les déclarations, sans exécuter le pilote physique.

## Boîte, livret et affiches

La page web/kit/index.html regroupe la maquette de la boîte, le livret A6 et les quatre affiches en français et anglais. Le gabarit carton-A3.pdf propose un prototype de 130 × 130 × 55 mm. Imprimer la première page en A3 à 100 %, contrôler la règle de 50 mm, essayer le pliage sur papier et vérifier le volume avec l’appareil et les deux rouleaux avant de passer au carton. La page 2 est le visuel sans le tracé de découpe. Pour reconstruire les PDF, utiliser Python 3, ReportLab et les polices Liberation Sans aux chemins indiqués dans art/print.py, puis exécuter `python3 art/print.py`.

## Atelier de filaments

L’atelier est indépendant du jeu. Voir lab/README.md pour reconstituer la planche interactive de 100 photos et retrouver leurs crédits. Les images de test ne sont pas incluses dans les sources.

## Reproduire les tests

* `make test` avec un compilateur C11. Vérifie les relevés des sept touches, la détection et la palette et les limites des déformations.
* `make -B ZIG=/chemin/vers/zig` recompile web/hunt.wasm avec Zig 0.14.1.
* `python3 package.py` produit la page autonome et l’archive dans le répertoire parent.
* La version à filaments a été vérifiée avec une source synthétique sous Node, les tests C. Aucun essai physique.

## Vision instantanée Action 3222538 — état du port

**Ne flasher aucun des profils publics de référence sur la 3222538. Aucun binaire pour cet appareil n’est inclus.** Le rapport décrit un NV3030B, une NOR 5e4015 et PA7 comme LED. Le [port Doom](https://github.com/matu6968/Action_Digital_Kids_Camera_DOOM) décrit la Vision 3216907 à écran ILI9225G et la Silvergear 3222882 à écran ST7789. Le [SDK examiné](https://github.com/matu6968/appotech-sdk/tree/9d2445caa5373ccbdcdfd69f813b705e9a3f2b78) utilise PA7 pour le papier sur la Silvergear. Les signaux de puissance, de chauffe et du moteur de cette dernière ne sont pas transposables à partir du seul nom du SoC.

camera/main.c utilise les API réelles de prévisualisation, capture brute, suspension du capteur et soumission d’une photo du SDK. La cible visée a une image logique 320 × 240. Le réticule est fixe, déplacer la caméra. SHUTTER ou PRINT capture et imprime. BACK annule ou acquitte une erreur, POWER demande l’arrêt. M bascule entre français et anglais. Le port suppose une photo NV21 640 × 480 et une sortie de référence de 384 × 512 points. Ces formats sont à confirmer pour la Vision. Le tampon photo sous-jacent du SDK épinglé est modifiable après arrêt du capteur. Aucun appel de prévisualisation ne se produit pendant le travail de l’imprimante. Ne pas réutiliser cette hypothèse avec un autre SDK sans vérifier la propriété des tampons.

Pour tester les appels sur ordinateur avec les déclarations du SDK et des périphériques factices, depuis ce répertoire :

```sh
git clone https://github.com/matu6968/appotech-sdk.git ../appotech-sdk
git -C ../appotech-sdk checkout 9d2445caa5373ccbdcdfd69f813b705e9a3f2b78
make check-sdk SDK=../appotech-sdk
```

Le test utilise les en-têtes Silvergear uniquement pour valider l’API. Il vérifie l’absence de capture sur image uniforme, la suspension avant impression, le contenu de la copie et l’intégrité du viseur. Il ne valide ni une édition de liens OpenRISC ni le matériel.

### Ce qui manque pour la carte exacte

1. Obtenir le dépôt de la démonstration sur cette Vision ou un dump d’origine complet de 2 097 152 octets et la référence sérigraphiée de la carte. Vérifier notamment NV3030B à 0x7e638. Le hash de BootROM seul n’identifie pas la carte.
2. Ajouter un profil distinct au SDK. Raccorder le panneau 8 bits et sa rotation, le rétroéclairage et les touches. camera/vision.h fournit le décodage ADC3 avec tolérance de 29. Utiliser les événements débouncés du SDK. Laisser PE15 intact.
3. Identifier le capteur, ses horloges, sa configuration et la géométrie des images. Vérifier en RAM la prévisualisation, la latence et le signal sur la machine. Identifier séparément la largeur de tête, le moteur, le papier, la thermistance, la surveillance de batterie, les limites d’énergie et les lignes partagées à partir de la carte et du firmware d’origine. Conserver les protections thermiques et de tension du constructeur. Valider l’arrêt et les défauts avant tout essai de chauffe.
4. Après validation du profil, intégrer camera/main.c, core/hunt.c, core/hunt.h et core/sound.h dans examples/phasme avec font.h de examples/printer-camera-demo et l’en-tête src/printer_image.h du même SDK. Le SDK compile main.c seul, qui inclut hunt.c. Adapter la géométrie du tirage et le contrat de tampon si nécessaire. Construire avec la chaîne OpenRISC AppoTech du SDK et le nouveau profil, contrôler la carte mémoire du lien et tester en RAM avec la caméra exacte.
