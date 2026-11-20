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

dejavu met moins de 3 s sur chacun de ces graphes (jusqu'à 825 000 sommets), sauf QR48 orbite sans
fixation, qui prend 22,8 s quand on le refait (section suivante).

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

## Recensement sur le benchmark (20/11)

Toutes les instances de la phase 1 du benchmark, les modèles de `dom/` et quelques instances de
`models/aut.mzn`, soit 279 runs. Pour chacun, MiniZinc aplatit pour baguette, baguette écrit son
`.opb` (avec `--time-limit 0.01`, parce que le `.opb` est écrit avant la recherche), puis
`opb2graph.py` et dejavu. `scripts/dvaction.py` calcule l'ordre exact du groupe induit sur les
coordonnées x (P1) ou sur les cases de A (P3) par Schreier-Sims, ses orbites et, pour A, s'il agit
par permutation des lignes et des colonnes. `scripts/dvcensus.sh` fait une instance,
`scripts/dvcensus-run.sh` lance une liste, chaque run dans son scope `dv-*`. Les fichiers sont dans
`$WORK/dvcensus/` (`jobs.tsv`, `census.tsv` avec une ligne par run, `out/NOM/` avec le `.fzn`, le
`.opb`, les générateurs et le `.map`). Les 279 runs ont pris 2 min à 16 en parallèle.

Les colonnes « sommes » et « XOR » sont `minweight_chk.mzn` avec ENC = 2 et ENC = 1. La colonne
« .opb du benchmark » est le fichier `.opb` du benchmark lui-même (Σ h·x − 2·(y en binaire) = 0),
sans baguette. L'ordre est celui du groupe induit sur les coordonnées. Il est égal à l'ordre donné
par dejavu sur tous les runs, sauf ceux de `aut.mzn` (voir plus bas).

| famille (instances) | groupe connu | sommes | XOR | .opb du benchmark |
|---|---|---|---|---|
| qr8, base de H, sans fixation (2) | Hamming étendu, AGL(3, 2), 1 344 | 24, orbites 4 + 4 | 2 | 24 |
| qr24, base de H, sans fixation (2) | M24, 244 823 040 | 240, orbites 12 + 12 | 1 | 240 |
| qr32 à qr104, base de H, sans fixation (10) | PSL(2, p), 14 880 à 546 312 | 1 | 1 (qr48) | 1 |
| toutes les bases de H, 3 coordonnées fixées (14) | | 1 | pas lancé | 1 |
| qr24orb, 759 octades, sans fixation (2) | M24 | 244 823 040, transitif | 1 | 244 823 040 |
| qr32orb, orbite des mots de poids 8, sans fixation (2) | PSL(2, 31), 14 880 | 14 880, transitif | 1 | 14 880 |
| qr48orb, 17 296 mots, sans fixation (2) | PSL(2, 47), 51 888 | 51 888, transitif | 1 | 51 888 |
| qr24orb, 3 coordonnées fixées (2) | fixateur de 3 points dans M24, M21 = PSL(3, 4), 20 160 | 20 160, orbites 21 + 1 + 1 + 1 | 1 (w4) | 20 160 |
| qr32orb, qr48orb, 3 coordonnées fixées (4) | 1 (PSL(2, p) n'a que l'identité qui fixe 3 points) | 1 | 1 (qr48orb w8) | 1 |
| codes aléatoires rand32 à rand80 (24) | 1 en général | 1 | 1 (rand48s1) | 1 |

Les modèles de `dom/` (`minweight_sym.mzn`, sommes, et `minweight_chk.mzn` pour `chk_*` et `gen_*`) :

| instance | groupe trouvé |
|---|---|
| `sym_p7_w2`, `sym_p7_w4` (Hamming étendu, 14 mots de poids 4, 3 coordonnées fixées) | 4, orbites 4 + 1 + 1 + 1 + 1. C'est le fixateur de 3 points dans AGL(3, 2), 1 344 / (8·7·6) |
| `sym_p23_w4_nofix`, `chk_g8` (ENC = 2) | M24, 244 823 040 |
| `sym_p23_w4`, `sym_p23_w8` (3 coordonnées fixées) | 20 160, orbites 21 + 1 + 1 + 1 |
| `sym_p23_w4_nofix_basis`, `chk_g8_basis` (ENC = 2) | 240, orbites 12 + 12 |
| `sym_p23_w4_basis`, `chk_g8_basis` (ENC = 1) | 1 |
| `sym_p31_w4_nofix` | 14 880 |
| `sym_p31_w4` | 1 |
| `sym_p47_w4_nofix`, `sym_p47_w8_nofix` | 51 888, transitif |
| `sym_p47_w8_f1` | 1 081 = 51 888 / 48, orbites 47 + 1 (le stabilisateur d'un point) |
| `sym_p47_w8_f2` | 23, orbites 23 + 23 + 1 + 1 |
| `sym_p47_w4`, `sym_p47_w8` (3 coordonnées fixées), et les 4 `sym_p47_*_basis` | 1 |
| `gen_qr72`, `gen_qr80`, `gen_qr104` (génératrice systématique [I \| A]), ENC = 1 et 2, avec ou sans fixation | 1 |

P3, `linear.mzn` (AAAI-26, sans leur brisure) et `linear_dom.mzn` avec LEX = 0, 32 instances
chacun. Le problème a pour symétries les permutations des k lignes de A (avec les colonnes
correspondantes de I_k) et des m = n − k colonnes de A, soit S_k × S_m, plus les changements de
base, qui ne sont pas des permutations de variables. dejavu trouve sur les 64 runs exactement
S_m × S_2, d'ordre 2·m! (vérifié instance par instance, de 2·10! à 2·34!). Chaque générateur
permute les lignes et les colonnes de A. Les colonnes sont toutes là. Des lignes, il ne reste que
l'échange des deux dernières. La variable X[s, j] (le XOR des lignes de s, colonne j) est définie
par X[s, j] = X[s − 2^low(s), j] ⊕ A[low(s) + 1, j]. Chaque chaîne part donc des lignes du haut
de s, et seule la première étape, X[{k−1, k}] = A[k−1] ⊕ A[k], est symétrique en ses deux lignes.
C'est la même perte que les chaînes de XOR de P1. `linear_dom.mzn` avec LEX = 1 (32 instances) et
`linear.mzn` avec SB = true (4 instances) ne gardent rien (groupe 1). C'est ce que la brisure doit
faire.

`aut.mzn`, 7 instances (ordre 7 à la longueur 72 avec k = 0 et 1, ordre 5 avec K = 1, Golay avec
p = 7 et p = 23). dejavu donne des ordres énormes (jusqu'à 5·10²¹¹), mais aucun de ses
générateurs ne touche une variable quand LEX = true. Ils échangent des contraintes identiques
après normalisation des signes (631 dans le `.opb` de p = 7, k = 1, et 631 générateurs).
Restreint aux littéraux, le groupe est trivial avec LEX = true, d'ordre 8 sans LEX pour Golay
(p = 7, c = 3, f = 3) et d'ordre 32 sans LEX pour p = 7, c = 10, k = 1. Je n'ai pas cherché ce
que sont ces 2-groupes. Avec k = 0, MiniZinc trouve l'incohérence à l'aplatissement et le `.opb`
est vide.

Temps. dejavu prend au plus 34 s par graphe. Les plus longs sont les orbites de QR48 sans
fixation ou avec une fixation (0,19 à 0,40 million de sommets, 14 à 34 s). Le graphe de
`lin_37_12_12` (1,0 million de sommets, groupe 2·25!) prend 7,6 s, celui de QR48 orbite en XOR
(0,82 million de sommets, groupe 1) 0,7 s, et ceux des bases et des codes aléatoires moins de
0,1 s. Le graphe QR48 orbite de la section précédente (`$WORK/dejavu/q48_orbit_e2.dimacs`)
reprend 22,8 s de CPU quand on le relance, ce qui corrige le « moins de 3 s » qu'elle donnait.
L'aplatissement et le `.opb` de baguette prennent au plus 26 s ensemble (QR48 orbite en XOR, et
`lin_37_12_12`).

Ce qui ressort :
- Tout ce qui est attendu est trouvé avec les sommes, à l'ordre exact. Le `.opb` du benchmark,
  où y est écrit en binaire, garde exactement les mêmes groupes que celui de baguette. Les XOR ne
  gardent rien, sauf un échange sur qr8.
- Les 3 coordonnées fixées de Golay laissent 20 160 symétries (M24 est 5-transitif), là où elles
  cassent tout pour les QR de longueur 32 et 48. Les preuves de `dom/` sur Golay fixé
  (`sym_p23_w4`, `sym_p23_w8`) ont donc encore un groupe de 20 160 éléments à casser, que dejavu
  donne directement.
- La base de H de Golay (et de qr8) garde un groupe de 240 (24) qui préserve les deux moitiés de
  [A | I]. Les bases de QR32 à QR104 ne gardent rien.
- Sur P3, les colonnes sont gardées et les lignes perdues par le partage des XOR. Pour les
  garder, il faudrait écrire X[s, j] comme la parité d'une somme (Σ_{i ∈ s} A[i, j] = 2y + X[s, j])
  au lieu d'une chaîne.
- L'ordre donné par dejavu peut compter des échanges de contraintes en double, qui ne sont pas
  des symétries des variables. Il faut lire l'ordre induit sur les variables (`dvaction.py`).

Je n'ai pas lancé les 19 instances d'optimisation `*_min`, qui n'ont pas de `.dzn` et dont le `.opb`
(`*_min_opt.opb`) a une ligne d'objectif que `opb2graph.py` ne lit pas. Leur H est celle des
instances de décision, et l'objectif somme tous les x avec le poids 1, donc il ne change pas le
groupe. Je n'ai pas lancé non plus `linear.mzn` avec T ≥ 0, ni `aut.mzn` avec K = 3 (plusieurs Go
à l'aplatissement).

## La brisure avec preuve, à partir de dejavu (20/11)

`scripts/dvbreak.py` et `scripts/dvrun.sh NOM DZN PROFONDEUR` (modèle `models/minweight_chk.mzn` en
sommes, sans coordonnée fixée). dejavu tourne sur le `.opb` de baguette. On prend une coordonnée c1
de plus grande orbite et on ajoute x_c1 ∨ ¬x_b pour chaque b de son orbite. Puis on colorie c1 à
part, dejavu redonne le stabilisateur (les symétries qui restent), et on recommence avec c2, et
ainsi de suite. Le témoin de chaque clause est un élément du stabilisateur courant qui envoie c_i sur
b, produit des générateurs de dejavu le long d'une transversale. baguette résout le modèle avec les
clauses, `domproof.merge` les retire et les redérive par `dom` (ordre x_c1, puis x_c2, …, un 1
d'abord), et VeriPB vérifie la preuve fusionnée. Le même calcul avec des témoins faux (la seule
transposition de x_ci et x_b) doit être refusé.

| instance | groupe | orbites | clauses | nœuds sans → avec | preuve fusionnée | témoins faux |
|---|---|---|---|---|---|---|
| Hamming, poids ≤ 2 (UNSAT) | 1 344, AGL(3, 2) | 8, 7, 6 | 18 | 15 → 5 | vérifiée | refusés |
| Hamming, poids ≤ 4 (SAT) | 1 344 | 8, 7, 6 | 18 | 4 → 4 | vérifiée | refusés |
| Golay, poids ≤ 4 (UNSAT), 3 niveaux | M24 | 24, 23, 22 | 66 | 209 → 21 | vérifiée, 0,21 s | refusés |
| même, 5 niveaux | M24 | 24, 23, 22, 21, 20 | 105 | 209 → 9 | vérifiée, 0,28 s | refusés |
| Golay, poids ≤ 8 (SAT), 3 ou 5 niveaux | M24 | | 66 ou 105 | 24 → 24 | vérifiée | refusés |
| QR32, poids ≤ 4 (UNSAT) | 14 880, PSL(2, 31) | 32, 31, 15 | 75 | 217 → 21 | vérifiée, 0,17 s | refusés |
| QR48, poids ≤ 4 (UNSAT) | 51 888, PSL(2, 47) | 48, 47, 23 | 115 | 11 491 → 45, 347 s → 2,3 s | vérifiée, 14,9 s | refusés |
| QR48, poids ≤ 8 (UNSAT) | 51 888, PSL(2, 47) | 48, 47, 23 | 115 | 15 945 → 1 273, 1 220 s → 48 s | vérifiée, 297 s | refusés |

Sur QR48 avec poids ≤ 8, la chaîne automatique donne exactement le nombre de nœuds de la chaîne de
`dom/` écrite à la main (1 273 avec b403e28, 138 clauses par 3-homogénéité), avec 23 clauses de
moins. Le troisième niveau, plus faible sur le papier (une orbite de 23), ne coûte rien sous cette
recherche. Coût de bout en bout sur QR48 avec poids ≤ 4 : dejavu sur trois niveaux 43 s (3,8 Go),
baguette 2,3 s, VeriPB 14,9 s, contre 347 s et 982 s de vérification sans brisure.

Remarques.
- Sur Hamming, dejavu trouve le groupe complet du code, AGL(3, 2), plus grand que le PSL(2, 7) que
  la chaîne de `dom/` utilisait à la main.
- Le troisième niveau suit le groupe. PSL(2, p) est 2-transitif mais pas 3-transitif, donc le
  stabilisateur de deux points a deux orbites (15 et 15 pour QR32, 23 et 23 pour QR48), et la
  troisième coordonnée n'est forcée que si le support touche son orbite. La chaîne de `dom/`
  utilisait l'homogénéité d'ordre 3 (les ensembles de 3 points), que la chaîne de stabilisateurs
  ne voit pas.
- Rien n'est écrit à la main : ni le groupe, ni les témoins, ni le relèvement aux variables
  auxiliaires (les y des sommes et leurs échelles d'ordre suivent dans les générateurs de dejavu).

## Les contre-exemples d'une autre session (20/11, `$WORK/dvcex/README.md`)

Aucune fausse symétrie, sauf une, avec un objectif (voir plus bas). Chaque générateur envoie chaque
contrainte de l'`.opb` sur une contrainte de l'`.opb`. Les cas trouvés sont des symétries du modèle que
dejavu ne voit pas.
- Deux contraintes équivalentes écrites différemment ont des couleurs différentes, parce que ni
  MiniZinc ni baguette ne divisent par le pgcd ni ne saturent (2y1+2y2+2y3 ≥ 4 contre x1+x2+x3 ≥ 2 :
  36 au lieu de 72 ; un coefficient 5 au-dessus du degré 2 : 4 au lieu de 8). On pourrait
  normaliser avant de colorier, mais la preuve devrait alors dériver l'image normalisée.
- Les valeurs d'un entier codé par ordre [c ≥ k] ne sont vues qu'au renversement près (3-coloration
  d'un triangle : 12 au lieu de 36).
- Avec un objectif, dejavu trouvait une « symétrie » qui envoie l'optimum sur une solution moins
  bonne. `opb2graph.py` refusait déjà `min:`. Depuis `3b4667a`, l'objectif est un sommet de couleur
  unique, et le cas ne donne plus que l'identité. Le même commit lit correctement un `<=` (il était lu
  comme `>=`) et refuse un terme non linéaire.
- Sur nos modèles, le partage des XOR par la plus petite ligne (`X[s] = X[s − low(s)] xor M[low(s)]`,
  dans golay.mzn, code.mzn, linear.mzn et linear_dom.mzn) garde les permutations de lignes à K = 2
  (12!², avec les colonnes) et les perd dès K = 3 (12! × 2). Il faudrait écrire les X[s] en sommes.
- Dans les modèles de réseaux (`shortvec.mzn`), les variables sont les coordonnées u dans une base G.
  Un automorphisme agit sur u par une matrice, pas par une permutation, comme les 3 bits de F8 dans
  R4. Sur Leech (M = 2, HALF = 12), dejavu ne trouve qu'un groupe d'ordre 20.

Conséquence pour la direction réseaux : pour que dejavu voie les symétries de Leech (son groupe
contient 2¹²·M24, qui agit sur les 24 coordonnées par permutations et changements de signe), il faut
prendre pour variables les 24 coordonnées du vecteur v = uG, avec v ∈ L comme contrainte. Les
changements de signe deviennent alors des renversements de l'encodage par ordre, si le domaine de
chaque coordonnée est symétrique.
