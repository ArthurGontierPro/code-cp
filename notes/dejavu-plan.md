# dejavu dans la chaîne : détecter les symétries, les casser, les prouver

Plan décidé le 20/11 avec Arthur. dejavu est l'outil de calcul de groupes d'automorphismes de
graphes de Markus Anders, celui qu'utilise satsuma. On le compile depuis les sources de satsuma
(`~/satsuma26/satsuma-kissat-satcomp26/solver/satsuma-src/dejavu/`) dans
`$WORK/dejavu-build/dejavu`. Il lit un graphe DIMACS coloré et donne l'ordre du groupe et ses
générateurs (`--grp-sz`, `--gens-file`).

## La chaîne visée

1. Le modèle global est aplati, puis baguette écrit le `.opb` que VeriPB vérifiera.
2. dejavu tourne sur le graphe de ce `.opb`. On le fait sur le `.opb` plutôt que sur le MiniZinc,
   parce qu'un témoin de dominance est une permutation des littéraux de la preuve qui envoie chaque
   contrainte sur une contrainte dérivable. Le groupe du `.opb` est donc exactement ce que VeriPB
   peut accepter.
3. On écrit des contraintes de brisure pour les générateurs ou une chaîne de stabilisateurs (un
   groupe de 10¹⁰ éléments ne se casse pas élément par élément), avec leurs pas `dom`, en
   généralisant `scripts/domproof.py`.
4. baguette prouve le modèle cassé, `scripts/dommerge.py` fusionne les deux preuves, et VeriPB vérifie
   le tout.

satsuma fait les étapes 2 à 4 pour la CNF. Ici le format est PB, avec des contraintes à coefficients.

## Limites à tester

1. **Quelles symétries perd-on en les calculant depuis le `.opb` ?** Le problème a un groupe (pour la
   distance minimale d'un code, le groupe d'automorphismes du code). L'encodage peut en perdre une
   partie, et dejavu ne voit que ce qui reste. Pertes attendues, à mesurer :
   - le choix des contraintes de parité (une base de 24 mots n'est stable que par un petit
     sous-groupe, alors que l'orbite des 17 296 mots de poids 12 est stable par tout le groupe) ;
   - les chaînes de XOR, dont les variables auxiliaires suivent l'ordre des coordonnées, si bien
     qu'une permutation des coordonnées n'envoie pas une chaîne sur une chaîne ;
   - un codage en bits qui rend linéaire une symétrie qui serait une permutation dans un autre codage
     (R4 : multiplier une case de F8 par ζ) ;
   - les coordonnées fixées et la normalisation, qui cassent ce qu'elles fixent ;
   - les variables auxiliaires de MiniZinc et de baguette (échelles d'ordre des entiers, partage de
     sous-expressions).
2. **La taille du groupe.** Il faut casser selon les générateurs ou une chaîne de stabilisateurs. La
   brisure est partielle mais sûre.
3. **La boucle paresseuse de R4.** La règle de dominance demande que l'image de chaque contrainte soit
   dérivable. Les mots ajoutés tour par tour ne forment pas un ensemble clos sous le groupe, et ce ne
   sont pas des conséquences des autres contraintes. La brisure ne se prouve donc que sur une
   formule close, par exemple les mots ajoutés d'avance.
4. **Le coût.** dejavu a pris 2,4 s sur le graphe de R4 (103 000 sommets, 1,9 million d'arêtes).

## Les tests, dans l'ordre

1. QR48, distance minimale, sans coordonnée fixée. Le groupe du problème est PSL(2, 47), d'ordre
   51 888. On compare le groupe trouvé par dejavu sur les `.opb` de baguette (`results/runs/X3_q48_nofix_*`)
   pour la base et l'orbite, avec les XOR et avec les sommes.
2. Golay, sur le modèle orbite des 759 octades. Le groupe est M24, d'ordre 244 823 040.
3. R4, le modèle d'ordre 7 sur 3 bits par case, contre le graphe one-hot de `scripts/o7graph.py`
   (384 × 7⁹ × 3).
4. Ensuite seulement, la brisure et sa preuve sur QR48, à comparer avec la preuve fusionnée de `dom/`.

## Résultats (20/11)

Outils : `scripts/opb2graph.py` (un `.opb` vers un graphe DIMACS coloré, avec un fichier `.map`
des sommets de littéraux), `scripts/dvorbits.py` (les orbites des coordonnées du code à partir des
générateurs de dejavu), `scripts/o7graph.py` (le modèle R4, en one-hot ou, avec `GRAPH=bits`, en
3 bits par case). Tous les fichiers sont dans `$WORK/dejavu/`.

| modèle | encodage | groupe attendu | groupe trouvé par dejavu sur le `.opb` |
|---|---|---|---|
| QR48, orbite des 17 296 mots, sans fixation | sommes | PSL(2, 47), 51 888 | 51 888, transitif sur les 48 coordonnées |
| même | chaînes de XOR | 51 888 | 1 |
| QR48, base de 24 mots | sommes | 51 888 pour le problème | 1 |
| même | chaînes de XOR | 51 888 pour le problème | 1 |
| QR48, orbite, 2 coordonnées fixées | sommes | le stabilisateur de 2 points, 23 | 23 (orbites de 23, 23, 1, 1) |
| QR48, orbite, 3 coordonnées fixées | sommes | 1 | 1 |
| Golay, orbite des 759 octades | sommes | M24, 244 823 040 | 2,44823·10⁸, transitif sur les 24 coordonnées |
| même | chaînes de XOR | M24 | 1 |
| R4, k = 4, mots ajoutés d'avance (graphe, pas `.opb`) | one-hot, sommets de parité | 384 × 7⁹ × 3 | 4,6487·10¹⁰ |
| même | 3 bits par case, sommets de parité | 384 × 7⁹ × 3 | 384 |

dejavu met moins de 3 s sur chacun de ces graphes (jusqu'à 825 000 sommets).

Ce qu'on perd en calculant depuis le `.opb`, mesuré :
- **Les chaînes de XOR perdent tout.** La variable auxiliaire acc_t d'une chaîne vaut la parité des t
  premières coordonnées du mot, dans l'ordre des coordonnées. Une permutation des coordonnées envoie
  le mot sur un autre mot, dont la chaîne n'a pas les mêmes préfixes, et aucune variable n'est
  l'image de acc_t. Un témoin de dominance envoie une variable sur un littéral, donc la règle de
  dominance ne peut pas utiliser ces symétries directement. Il faudrait d'abord introduire dans la
  preuve les variables des chaînes permutées (par la règle de redondance) et prouver leur
  équivalence, ce qui coûte cher. Avec les sommes (Σ x = 2y), les y suivent les mots et tout le groupe reste visible,
  échelles d'ordre de baguette comprises.
- **Le choix des contraintes de parité.** La base de 24 mots ne garde aucune symétrie, alors que le
  problème a les mêmes. Il faut un ensemble de contraintes clos sous le groupe (l'orbite), ce que
  la piste 7 avait déjà montré à la main.
- **Le codage des valeurs.** En 3 bits, une case de F8 ne montre ni les changements d'échelle ni le
  Frobenius (x²·e1 a pour image x⁴·e1, qui n'est pas dans la base). En one-hot, on les voit.
- **Les fixations** cassent exactement ce qu'elles fixent : 23 symétries restent après 2
  coordonnées, ce qui est le stabilisateur de 2 points dans PSL(2, 47).
- **Les variables auxiliaires de MiniZinc et de baguette** ne coûtent rien sur ces modèles avec les
  sommes. Les échelles d'ordre [y ≥ k] suivent les permutations des mots.

Conséquence pour la chaîne : on écrit les parités en sommes partout où l'on veut casser des
symétries avec preuve. C'est aussi l'encodage où baguette apprend le mieux (`dom/report.md`).

## Implications

1. Pour casser des symétries avec preuve, on écrit les parités en sommes (Σ x = 2y). Les chaînes de
   XOR cachent tout le groupe à dejavu, et la règle de dominance ne peut pas utiliser ces symétries
   directement. Les sommes sont aussi l'encodage où baguette apprend le mieux.
2. Le modèle doit être clos sous le groupe : l'orbite des mots de poids minimal plutôt qu'une base,
   l'ensemble complet des mots ajoutés d'avance plutôt que les mots trouvés tour par tour.
3. Si une symétrie agit linéairement sur un codage en bits, il faut un codage où elle devient une
   permutation (one-hot pour F8), ou se contenter de la partie visible.
4. dejavu remplace le groupe écrit à la main. La piste 7 (`dom/`) supposait PSL(2, p). On peut
   maintenant le lire sur le `.opb` et vérifier qu'on ne casse que des symétries de la formule
   vérifiée.
5. Pour baguette (M13-codes-leads-T2, détecter les symétries) : la détection doit se faire sur le
   `.opb` que la preuve vérifie, et elle ne trouve rien sur un modèle de codes aplati avec
   `bool_xor`. Un utilisateur qui veut la brisure doit écrire ses parités en sommes, ou baguette
   devrait proposer une parité native symétrique.
6. Pour R4, le modèle de la boucle paresseuse (3 bits, parités en chaînes partagées, normalisation)
   ne montre aucune symétrie à dejavu. Ce qui est cassé là (normalisation TOPS, lex-leader de la
   piste 1) reste justifié hors de la preuve.
