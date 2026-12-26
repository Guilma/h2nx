# h2nx sur un Mac

Le Mac fabrique **un seul fichier, `h2nx.nro`**, à partir de votre propre disque de Halo 2. Sur la carte SD, il ne vous reste qu'à mettre ce fichier et votre `.iso`. Ni Docker ni machine virtuelle. Mac Apple silicon ou Intel, macOS 13 ou plus récent, y compris un macOS qui tourne lui-même dans une machine virtuelle.

## Il vous faut

- **Votre disque Halo 2** (Xbox, USA/Europe), copié en image `.iso` ou `.xiso`.
- **Une Switch avec custom firmware**, qui ouvre le menu Homebrew.
- **20 Go libres** sur le Mac, et la place de l'image sur la carte SD.

## 1. Fabriquer h2nx.nro

Ouvrez le Terminal, tapez `bash ` (avec l'espace), glissez-y **h2nx pour Mac.command**, puis Entrée. Une page s'ouvre dans votre navigateur : choisissez l'image, cliquez sur **Fabriquer**. Comptez de 30 minutes à plus d'une heure la première fois ; les outils (Homebrew, devkitPro) s'installent tout seuls, et macOS demande votre mot de passe pour eux. Arrêté, le travail reprend d'où il en était.

La page est servie par votre Mac à lui seul. Pour s'en passer : `bash "h2nx pour Mac.command" --terminal --help`.

## 2. Mettre les deux fichiers sur la Switch

Dans le dossier `switch/h2nx` de la carte SD : `h2nx.nro` et votre `.iso`, quel que soit son nom. La page copie `h2nx.nro` pour vous, sur la carte ou par Wi-Fi.

- **Carte en FAT32 ?** Elle refuse les fichiers de plus de 4 Go. Cliquez sur « Découper l'ISO » : la page en fait des morceaux (`halo2.xiso.00`, `.01`), que h2nx lit comme un seul disque, et les copie avec le reste. Retirez alors l'ancien `.iso` de la carte.
- **À la main dans le Finder**, ne remplacez jamais le dossier `switch` entier : vos autres homebrews seraient effacés. Si la Switch ne voit pas h2nx ensuite : Hekate, *Tools*, *Arch bit • RCM • Touch*, *Fix Archive Bit*.

## 3. Jouer

Maintenez **R** en lançant un jeu, puis ouvrez **h2nx** dans le menu Homebrew. La première fois, un menu propose :

- **Jouer depuis l'image** : tout de suite. h2nx lit le jeu dans l'`.iso`, sans rien extraire.
- **Installer sur la carte** : extrait le jeu (environ 4,5 Go), puis propose de supprimer l'image.
- **Vitesse du processeur** : 1020 MHz comme d'habitude, 1224 ou 1785. Plus vite peut fluidifier les combats, avec plus de chaleur et moins de batterie.

Le premier démarrage prépare ensuite les graphismes, une seule fois : laissez la Switch branchée. Les suivants vont droit au jeu. **L** maintenu au lancement rouvre le menu.

## Pourquoi le Mac reste nécessaire une fois

haloce-nx est une décompilation : son code est public, et son `.nro` ne contient rien du jeu. h2nx est une recompilation : son `.nro` **est** le code de votre disque, traduit puis compilé. Il ne peut donc pas être fourni tout fait, et la Switch n'a pas de quoi le compiler.

## En cas de problème

- **Effets sonores non lus :** le jeu marche, sans réverbération ni voix radio. Joignez `build/host/build.log` et `build/host/run.*/log.txt` à un rapport.
- **La fabrication s'arrête :** « Ouvrir le journal complet » montre `build/mac.log`. Si la mémoire manque : `--terminal --jobs 2`.
- **Un problème sur la Switch :** le détail est dans `switch/h2nx/h2nx.log`. Si le jeu se comporte mal depuis l'image, essayez **Installer sur la carte** (L au lancement).
- **Avec Docker ou Podman** (Mac physique) : `./build.sh --container --on-switch --disc … --update …` prépare aussi les graphismes, à copier à côté de `h2nx.nro`.
