# R4, ordre 7 : le code D de longueur 70 avec D0 fixé

Commencé le 19/11 au soir. Le but est de refaire le théorème 4.2 de Feulner et Nebe (arXiv
1110.6012, section IV) par des problèmes CP bornés, au lieu de la boucle paresseuse monolithique de
`models/aut.mzn` (`notes/aut-order-p.md`), qui ne dépassait pas d = 8.

## Ce qui change par rapport à aut.mzn

On ne cherche plus le code C de longueur 72. Feulner et Nebe n'utilisent que son noyau D sur les 70
positions des cycles (les mots de C nuls sur les deux points fixes), qui doit avoir d ≥ 16 :

    D = φ0(D0) ⊕ φ1(C1) ⊕ φ2(C1⊥),   C1 ≤ F8^10 de dimension k,   longueur 70, dimension 34.

Leur lemme 4.1 dit que D0 est équivalent au sous-code doublement pair E de F2^5 ⊗ (1,1). Les 945
copies de E sont les images par les permutations des 10 cycles. Comme on cherche C1 sans le prendre
à équivalence près, on peut fixer D0 = E (paires de cycles (0,1), (2,3), …, (8,9)). Les symétries
qui restent sont celles qui gardent E : permuter les paires, échanger les deux cycles d'une paire,
décaler chaque cycle (c'est multiplier une coordonnée de C1 par un élément de F8*), et le Frobenius.
La partie C0 que aut.mzn devait trouver seule disparaît.

`scripts/o7.py` construit les 34 générateurs binaires de D à partir de M (C1 = [I_k | M]) et vérifie
le corps, le rang 34, la double parité et l'auto-orthogonalité (`o7.py selftest`). `scripts/dmin.c`
calcule la distance minimale sous une borne par deux ensembles d'information disjoints (contrôlé sur
Golay, d = 8, et QR48, d = 12).

## k = 3 : fait, de deux façons

Pour k = 3, d(C1⊥) ≥ 4 dit que les 10 colonnes de [I_3 | M] forment un arc de 10 points de PG(2, 8),
donc une hyperovale. Tout triplet de coordonnées est alors un ensemble d'information et toutes les
cases de M sont non nulles, ce qui permet de mettre M[0][j] = 1 et M[r][0] = 1.

- Énumération (`scripts/o7k3.py`, 7 min) : 7 200 matrices M normalisées, c'est-à-dire 10 hyperovales
  par repère fois 6! ordres des 6 autres points. Toutes ont d(C1) = 8 et d(C̃1) ≥ 16, ce qui est la
  ligne k = 3 du tableau I (un seul C1, qui passe le filtre). Toutes donnent d(D) = 8.
- CP (`models/o7.mzn`, `scripts/o7cegar.py k3cegar 3 k3`, Chuffed) : le premier tour trouve une M
  dont le D a 5 348 mots de poids < 16. Avec ces 5 348 contraintes, le second tour est UNSAT à la
  racine (1 nœud). L'aplatissement prend 140 s.

- CP sans l'argument d'hyperovale (`SEED=3 SEEDE=1 o7cegar.py k3ts 3 tops`) : avec la normalisation
  générale TOPS, qui n'impose pas les cases non nulles, et 84 395 mots ajoutés d'avance (voir plus
  bas), le premier tour est UNSAT en 16 nœuds et 11 s. Sans ces mots, le second tour ne finit pas en
  5 min.

- Preuve : le même tour avec les XOR en clauses (`XORCL=1`), résolu par baguette b403e28 avec
  `--proof`. UNSAT en 17 nœuds et 16,8 s, une preuve de 2,7 Mo, que VeriPB 3.0.2 vérifie en 1,05 s
  (`$WORK/o7/k3proof/`, `proof.sh`). La preuve couvre le modèle tel qu'il est écrit, c'est-à-dire les
  84 395 mots et la normalisation TOPS. Ce qui reste hors preuve est listé à la fin.

La FlatZinc est écrite directement par `o7cegar.py` (une variable de parité par ensemble de bits de
M, partagée entre les mots, et une inégalité par mot). Le tour qui prenait 140 s par MiniZinc en
prend 0,9.

La raison est simple, et elle se lit à la main. Prenons le mot de φ0(E) qui vaut 1 sur les cycles
0 à 3 (deux paires) et ajoutons-lui b·(ligne 0 de [conj(M)^T | e2 I]), dont le support est
exactement {0, 1, 2, 3} une fois M normalisée. Sur chacun de ces 4 cycles le bloc vaut e0 + (un
élément non nul de K2), de poids 3. Le mot pèse 12. Sept mots de ce type ne dépendent que des cases
normalisées, et ils suffisent à la racine.

## La condition générale qui en sort

Si une réunion S de deux paires de E porte un mot de poids 4 de C1 ou de C1⊥, alors D a un mot de
poids 12. Donc, pour un vrai code :
- C1⊥ n'a pas de mot à support dans S, c'est-à-dire que les colonnes de [I | M] sur S sont de
  rang 4 ;
- C1 n'a pas de mot à support dans S, c'est-à-dire que les colonnes sur le complémentaire (trois
  paires) sont de rang k.

Pour k = 3 la première condition est impossible, d'où l'exclusion. Pour k = 4, chaque réunion de
deux paires est un ensemble d'information, et on peut prendre {0, 1, 2, 3} sans découper en cas.
Pour k = 5, {0, 1, 2, 3} est de rang 4 et la réunion des paires (0,1), (2,3), (4,5) de rang 5, donc
on peut prendre {0, 1, 2, 3, 4} après un échange dans la paire (4,5). Les k ≥ 6 se ramènent à
10 − k (échanger C1 et C1⊥ en renversant les cycles, ce qui garde E).

Pour k = 4 et 5, les cases de M peuvent être nulles. La normalisation `TOPS` de `models/o7.mzn`
met à 1 la première case non nulle de chaque colonne, puis, ligne par ligne, la première case non
nulle qui n'est pas en tête de sa colonne. Le Frobenius et les permutations de paires qui gardent
l'ensemble d'information ne sont pas cassés.

## Les mots ajoutés d'avance

`SEED=3` ajoute tous les mots sans partie E qui ont au plus 3 coefficients non nuls sur les lignes de
C1 et de C1⊥. Ils disent d(C1) ≥ 4 et d(C1⊥) ≥ 4, parce qu'un tel mot pèse 4 par coordonnée F8 non
nulle. `SEEDE=1` ajoute, pour chaque réunion S de deux paires, le mot de E sur S plus toutes les
combinaisons des lignes de C1 et de C1⊥ dont la coordonnée identité est dans S. Ce sont les mots de
poids 12 décrits plus haut. Chacun de ces mots est une contrainte vraie pour tout vrai code.

## Les mots légers d'un code k = 3

Sur une des 7 200 matrices, D a 735 mots de poids < 16, de trois types, et tous utilisent E.
- 35 mots de poids 8 : E sur 4 paires (8 cycles), et des composantes K1 et K2 non nulles sur ces
  8 cycles, qui ramènent chaque cycle à un poids de 1.
- 70 mots de poids 12 : E sur 2 paires et un mot de C1⊥ de poids 4 sur les mêmes cycles (10
  réunions de paires fois 7 scalaires), le type décrit plus haut.
- 630 mots de poids 12 : E sur 2 paires, des composantes K1 et K2 sur 8 cycles, de poids 1 sur les
  4 cycles de E et 2 sur les 4 autres.

## k = 4 et 5 : la boucle paresseuse ne converge pas vite (19/11, nuit)

Toutes les boucles partent de 84 395 mots ajoutés d'avance (`SEED=3 SEEDE=1`, normalisation TOPS)
et tournent dans des scopes systemd à 32 Go, sous `$WORK/o7`.

| boucle | réglage | après | tours | mots | dernier tour |
|---|---|---|---|---|---|
| k4tops | une solution par tour | 1 h 30 (arrêtée) | 28 | 100 026 | 287 s, 4 369 nœuds |
| k5tops | une solution par tour | 1 h 30 (arrêtée) | 37 | 107 425 | 321 s, 3 805 nœuds |
| k4frob | plus les images de Frobenius | 1 h | 23 | 122 629 | 358 s, 3 591 nœuds |
| k5frob | plus les images de Frobenius | 1 h | 26 | 136 230 | 309 s, 2 236 nœuds |
| k4m | Frobenius, 50 solutions par tour | 30 min | 3 | 274 564 | 456 s |
| k5m | Frobenius, 50 solutions par tour | 30 min | 3 | 296 565 | 1 056 s |

Suite de la nuit : `k4m` s'est arrêtée au tour 5, qui a atteint la limite d'1 h sans solution
(UNKNOWN, pas UNSAT). Avec 336 416 mots, le modèle a 3,1 millions de variables booléennes, et
Chuffed ne fait plus que 2 à 3 nœuds par seconde. `k5m` en était au même point au tour 4 (6
solutions en 1 h, 305 889 mots), et je l'ai arrêtée. Prendre 50 solutions par tour fait grossir le
modèle trop vite. Les boucles `k4frob` et `k5frob` continuent (tours de 12 min vers 23 h).

À chaque tour, d(D) = 12 (8 pour certaines des 50 solutions). Les mots légers sont tous de poids
8 ou 12. Chaque tour ajoute 400 à 700 mots par solution, et le temps d'un tour croît avec le
modèle. Les boucles `k4frob`, `k5frob`, `k4m` et `k5m` continuent la nuit.

Pourquoi c'est lent, et c'est une estimation, pas une mesure : chaque tour exclut le voisinage d'une M, alors que le
nombre de M normalisées à exclure est de l'ordre des 177 850 classes de C1 qui passent le filtre
C̃1 chez Feulner et Nebe, multiplié par les copies qui restent après la normalisation (le groupe qui
garde E et l'ensemble d'information, d'ordre 384 pour k = 4, et le Frobenius).

Ce qui pourrait débloquer :
- casser le groupe d'ordre 384 (permutations des paires dans l'ensemble d'information et hors de
  lui, échanges dans les paires) après renormalisation, par un ordre lex sur M. On peut le
  justifier dans la preuve par dominance, comme la piste 7 ;
- ajouter d'avance tous les mots du type qui domine (E sur deux paires, plus un couple (a, b) de
  C1 × C1⊥ sur huit cycles, de poids 1 sur les cycles de E et 2 ailleurs), après avoir compté
  combien de vecteurs de coefficients cela fait ;
- découper par le motif des zéros de M (k = 4 : M est 4 × 6), ce qui donne des sous-problèmes
  indépendants à lancer en parallèle.

## Ce qui n'est pas certifié

- Le lemme 4.1 (D0 ≅ E) et le type de cycles 7^10 1^2 viennent de la littérature.
- La construction de D (o7.py) est vérifiée par ses propriétés (rang, orthogonalité, double
  parité), pas par une preuve.
- Les contraintes ajoutées par la boucle sont des mots de D écrits comme fonctions de M. Chacune est
  vraie pour tout vrai code, mais leur traduction en bits n'est contrôlée que sur la M du tour où
  elles sont trouvées (assert dans `o7cegar.py`).
- La normalisation TOPS et le choix de l'ensemble d'information sont justifiés dans ce fichier, pas
  dans la preuve (il faudrait des pas de dominance, comme pour la piste 7).

## dejavu : le groupe du modèle, calculé (20/11)

`scripts/o7graph.py K OUT.dimacs [ZEROFILE]` écrit le modèle sous forme de graphe coloré pour dejavu
(compilé depuis les sources de satsuma, `$WORK/dejavu-build/dejavu`, `--grp-sz`). Pour que dejavu
voie les symétries, le graphe doit être écrit d'une certaine façon (en-tête du script) :
- sans normalisation, puisqu'elle casse justement les symétries qu'on cherche ;
- chaque case de M en one-hot (8 indicateurs reliés à un sommet « exactement un »). Multiplier une
  case par ζ permute alors ses indicateurs, ce qu'aucun codage sur 3 bits ne montre ;
- chaque bit d'un mot comme un seul sommet de parité relié à ses indicateurs, sans chaîne de
  Tseitin, dont l'ordre casserait la symétrie ;
- un ensemble de contraintes clos sous le groupe, c'est-à-dire les seuls mots ajoutés d'avance
  (`SEED=3 SEEDE=1`), pas ceux des tours ;
- aucun sommet interchangeable qui ne vienne pas du problème. Un premier essai donnait
  4,4·10⁴⁹⁷⁰¹ symétries à cause des sommets auxiliaires de multiplicité et des mots jumeaux.

Pour k = 4 (103 231 sommets, 1,9 million d'arêtes, 2,4 s), dejavu trouve 4,6487·10¹⁰ symétries,
c'est-à-dire exactement 384 × 7⁹ × 3. Ce sont les permutations de cycles, les changements d'échelle
et le Frobenius. Il n'y a pas de symétrie cachée. Avec un motif de zéros colorié à part
(`k4z4_025`), le stabilisateur vaut 4 × 7⁹ × 3, ce qui confirme l'orbite de 96 calculée par
`o7zeros.py`.

Le même calcul a montré que 72 366 des 84 395 mots ajoutés d'avance sont des jumeaux. Un mot et ses
7 décalés par σ ont le même poids pour toute M, donc ils donnent la même inégalité. `write_fzn`
n'écrit plus qu'une fois chaque inégalité. Sur k = 3, la FlatZinc passe de 48 à 13 Mo et le tour de
11 à 6,2 s, avec le même UNSAT.

## Piste 2 : les formes des mots légers

Fait avec `scripts/o7words.py`, sous `$WORK/o7/words/`. Les M viennent de deux boucles à 200
solutions par tour (`k4w` et `k5w`, `NSOL=200 TL=600`, arrêtées après le tour 2) et des boucles de
référence `k4base` et `k5base` décrites plus bas. Pour chaque M, `o7words.py` liste les mots de poids
< 16 de D par `dmin` et les décompose, comme la boucle.

Je range un vecteur de coefficients dans la classe (p, i, o) quand le mot a E sur p paires, i
coefficients non nuls sur les cycles de ces paires et o sur les autres cycles. La classe ne dépend
pas de M. Les tailles sont comptées à décalage par x près, parce qu'un mot et ses 7 décalages donnent
la même inégalité. La colonne « M » donne la part des M qui ont au moins un mot léger dans la classe.
C'est elle qui compte pour une famille ajoutée d'avance, parce qu'une M est exclue dès qu'un seul de
ses mots légers est dans la famille.

| classe (p, i, o) | taille | k = 4, tour 1 (mots, M) | k = 4, tour 2 | k = 5, tour 1 | k = 5, tour 2 |
|---|---|---|---|---|---|
| (2, 4, 3) | 23 529 800 | 30 %, 100 % | 28 %, 100 % | 19 %, 100 % | 25 %, 100 % |
| (2, 4, 4) | 123 531 450 | 22 %, 100 % | 25 %, 100 % | 19 %, 99,5 % | 28 %, 100 % |
| (4, 8, 1) | 57 648 010 | 12 %, 100 % | 13 %, 100 % | 5 %, 94,5 % | 11 %, 100 % |
| (2, 4, 2) | 2 521 050 | 6 %, 99,5 % | 8 %, 99,5 % | 8 %, 100 % | 8 %, 100 % |
| (0, 0, 6) | 3 529 470 | 4 %, 97 % | 4 %, 98 % | 21 %, 100 % | 5 %, 99 % |
| (0, 0, 5) | 605 052 | 1,7 %, 80 % | 0,8 %, 45 % | 3 %, 99,5 % | 0,9 %, 46 % |
| (0, 0, 4) | 72 030 | 1,9 %, 55 % | 0,05 %, 4 % | 12 %, 100 % | 0,05 %, 4 % |
| (2, 4, 1) | 144 060 | 0,2 %, 16 % | 0,2 %, 16 % | 0,7 %, 97 % | 0,6 %, 41 % |

Les échantillons ont 200 M au tour 1 et 183 au tour 2 pour k = 4, 200 et 70 pour k = 5, avec 550 à
1 170 mots légers par M. Tous les mots sont de poids 12 ou 8, et le poids 8 fait 2,2 % des mots du
tour 1 pour k = 5 et moins de 0,1 % ailleurs. Le détail par forme de cycle (partie e, K1, K2 et poids
de chaque bloc) est dans `$WORK/o7/words/shapes4.txt` et `shapes5.txt`.

Ce qui en sort.
- Le type qui domine est celui de k = 3. Le mot a E sur deux paires S, un coefficient non nul sur
  chacun des 4 cycles de S (blocs de poids 1, parfois 3) et 2 à 4 coefficients hors de S (blocs de
  poids 2 ou 4). Les classes (2, 4, 3) et (2, 4, 4) font la moitié des mots, mais elles ont 2·10^7 et
  10^8 vecteurs. La famille « E sur S, coefficients sur S et deux autres paires » de la section
  précédente en a environ 7·10^7. Aucune n'est à portée.
- La plus petite classe qui touche toutes les M est (2, 4, 2), avec 2 521 050 vecteurs. Elle touche
  413 des 415 M de k = 4 et les 311 M de k = 5, y compris les 23 et 32 M des tours 10 à 32 et 10 à 41
  de `k4base` et `k5base`. Elle dépasse le budget de 5 fois. `o7cegar.py` garde en Python les termes
  de chaque mot (12,8 Go pour les 340 000 mots de `k4seed`), ce qui ferait près de 100 Go, donc je ne
  l'ai pas lancée.
- La classe (0, 0, 4), sans E et avec 4 coefficients, n'a que 72 030 vecteurs et touche toutes les M
  du tour 1 pour k = 5. Mais les mots de ce type trouvés au tour 1 suffisent presque, et seulement 4 %
  des M du tour 2 (4 des 23 M et 4 des 32 M des tours ≥ 10) en ont encore.
- Je n'ai pas de M des tours tardifs des anciennes boucles. `fzn-chuffed -n 100` sur la FlatZinc du
  tour 57 de `k4frob` et du tour 61 de `k5frob` n'a trouvé aucune solution en 1 h, et je l'ai arrêté.

### Mesure

Les boucles de référence sont relancées avec l'écrivain actuel, qui n'écrit qu'une inégalité par
orbite de décalage (`k4base` et `k5base`, `SEED=3 SEEDE=1 FROB=1`, une solution par tour). Elles
trouvent les mêmes M que `k4frob` et `k5frob`, avec les mêmes nœuds et les mêmes nombres de mots
légers, et chaque tour va 1,7 fois plus vite pour cette seule raison (tour 30 de k = 4 atteint en
3 862 s au lieu de 6 615, tour 41 de k = 5 en 6 357 s au lieu de 11 176, sur une machine plus
chargée). Les boucles avec famille ajoutent `SEEDFILE`.
- `k5seed` ajoute la classe (0, 0, 4) (72 030 vecteurs, 156 425 mots au départ au lieu de 84 395).
- `k4seed` ajoute la classe (2, 4, 2) restreinte à S = cycles 0 à 3 (252 105 vecteurs, 336 500 mots
  au départ). Elle touche 54 % des M du tour 1, 46 % de celles du tour 2 et 10 des 23 M des tours ≥ 10
  de `k4base`.

| boucle | durée | tours | d(D) | tour 10 (s, cumul) | tour 15 | dernier tour |
|---|---|---|---|---|---|---|
| k4base | 1 h 18 | 32 | 8 au tour 1, puis 12 | 50, 230 | 108, 656 | 357 s, 5 726 nœuds |
| k4seed | 1 h 18 | 15 | 8 au tour 1, puis 12 | 389, 2 019 | 561, 4 303 | 561 s, 2 013 nœuds |
| k5base | 1 h 51 | 41 | 8 au tour 1, puis 12 | 38, 234 | 79, 528 | 455 s, 4 982 nœuds |
| k5seed | 1 h 51 | 41 | 8 aux tours 1, 7 et 19, sinon 12 | 68, 442 | 83, 830 | 398 s, 2 624 nœuds |

Aucune boucle n'atteint UNSAT et d(D) ne passe jamais au-dessus de 12. Pour k = 5, la famille
(0, 0, 4) divise par deux environ les nœuds d'un tour à partir du tour 10 (2 624 contre 4 982 au tour
41), mais chaque nœud coûte plus cher, et les deux boucles arrivent au tour 41 au même moment (6 148 s
contre 6 357). Pour k = 4, la famille (2, 4, 2) sur S = {0, 1, 2, 3} laisse les nœuds au même niveau
(2 013 contre 2 172 au tour 15) et rend chaque tour 5 à 8 fois plus lent, parce que le modèle a
268 000 inégalités au lieu de 19 500. Ajouter d'avance une famille de mots définie sans M ne débloque
donc pas la boucle. La seule classe qui touche toutes les M est trop grosse pour être écrite mot par
mot, et les petites classes sont soit apprises dès le tour 1, soit trop rares.

## Piste 3 : découper par le motif des zéros de M

Fait le 20/11 (10 h à 14 h 30). Script `scripts/o7zeros.py` (énumération, FIXFILE, bilan des logs),
runs dans `$WORK/o7/zeros/`.

### Les conditions sur le support

Z est la matrice k × (10 − k) des cases non nulles de M. Un support est écarté s'il viole une des
conditions suivantes, qui valent pour tout vrai code.
- Lignes. Chaque ligne de [I | M] est un mot de C1, et un mot de C1 de poids w donne un mot de D de
  poids 4w. Comme d(C1) ≥ 4, chaque ligne de M a au moins 3 cases non nulles.
- Colonnes. C1⊥ est engendré par [conj(M)^T | I], donc chaque colonne de M a au moins 3 cases non
  nulles, par le même argument.
- Réunions de deux paires. Pour chacune des 10 réunions S de deux paires de E, les colonnes de
  [I | M] sur S sont de rang 4 et celles du complémentaire de rang k (section « La condition
  générale »). Le rang est majoré par le rang structurel, c'est-à-dire le couplage maximum du graphe
  biparti des cases non nulles. Le script le teste par la condition de Hall, et un support dont le
  rang structurel est trop petit est écarté.

Ce sont les seules conditions utilisées. J'ai regardé deux autres pistes. La condition « 3 colonnes
quelconques indépendantes » (d(C1⊥) ≥ 4) est déjà impliquée par les poids des colonnes, et les mots
de poids 8 (E sur quatre paires) dépendent des valeurs de M et pas seulement du support.

Trois contrôles, faits dans le scratchpad et non gardés.
- Sur 200 000 supports tirés au hasard par k, aucun support écarté n'a de remplissage aléatoire
  dans F8* qui vérifie les vraies conditions de rang (20 essais chacun). Le filtre ne retire donc
  rien à tort sur cet échantillon.
- Chaque représentant d'orbite a un remplissage qui vérifie les vraies conditions (30 essais au
  plus), donc les comptes ci-dessous sont exacts pour ces conditions.
- Les 200 solutions de `$WORK/o7/words/k4w.sols` passent toutes le filtre (`o7zeros.py check`). 114
  ont le support plein, 83 un seul zéro (k4z1_055) et 3 deux zéros (k4z2_050).

### Le groupe et les orbites

G est formé des permutations des 10 cycles qui gardent les paires de E et l'ensemble d'information
0..k−1, obtenues en filtrant les 5! · 2^5 permutations qui gardent les paires. Ses ordres sont 384
pour k = 4 et 64 pour k = 5, comme prévu. dejavu donne aussi un stabilisateur d'ordre 4 pour
k4z4_025, dont l'orbite a 96 éléments. Pour k = 5 il y a en plus τ, qui renverse chaque cycle (K1 ↔
K2) et envoie le cycle c sur 9 − c. τ garde E et envoie D(M) sur D(M') avec C1' l'image de C1⊥, et
Z(M')[r][j] = Z(M)[4 − j][4 − r]. Je l'ai vérifié sur 300 M aléatoires (l'image de D(M) est engendrée
par `o7.gens(M')` et les supports se correspondent). On ne lance donc qu'une orbite de G par paire
{O, τ(O)}.

| k | supports (lignes ≥ 3) | après les conditions | orbites de G | orbites de ⟨G, τ⟩ |
|---|---|---|---|---|
| 4 | 3 111 696 | 9 261 | 57 | |
| 5 | 1 048 576 | 248 826 | 4 615 | 2 465 |

Orbites de G par nombre de zéros (k = 4 au plus 6 zéros, k = 5 au plus 10).

| zéros | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| k = 4 | 1 | 1 | 5 | 8 | 17 | 13 | 12 | | | | |
| k = 5 | 1 | 4 | 20 | 76 | 261 | 633 | 1 133 | 1 302 | 887 | 273 | 25 |
| k = 5, ⟨G, τ⟩ | 1 | 3 | 12 | 43 | 142 | 336 | 595 | 685 | 475 | 155 | 18 |

Le support plein est une seule orbite pour chaque k. Les tailles d'orbite sont dans
`$WORK/o7/zeros/k4.orbits` et `k5.orbits` (de 12 à 384 pour k = 4, de 1 à 64 pour k = 5).

### Les runs

Chaque orbite est lancée par `SEED=3 SEEDE=1 FROB=1 FIXFILE=<orbite>.fix TL=3600 o7cegar.py <orbite> k
tops`, où le FIXFILE force chaque case à zéro ou non nulle. Il y a au plus 40 scopes à la fois.
o7cegar.py est figé, au commit 8502341 pour k = 4 et au commit 93777d2 pour k = 5. Le second
n'écrit qu'une fois chaque inégalité, donc les temps de tour de k = 4 et de k = 5 ne se comparent pas.

Pour k = 4, les 57 orbites ont tourné, avec 2 h par orbite à zéros et sans limite pour le support
plein.
- 2 orbites UNSAT au tour 2, k4z6_000 (orbite de 16, 95 s) et k4z6_004 (orbite de 32, 41 s). Elles
  couvrent 48 des 9 261 supports.
- Les 54 autres orbites à zéros ont atteint les 2 h entre le tour 25 et le tour 47 (médiane 41), avec
  d(D) = 12 et 1 400 à 1 900 mots nouveaux à chaque tour, comme le support plein.
- Le support plein (k4z0_056) en était au tour 39 après 4 h et je l'ai arrêté (tour 39 en 1 071 s).
- Au tour 30, un tour prend 104 à 863 s sur les supports à zéros (médiane 229 s), contre 668 s pour
  le support plein. Fixer les zéros rend donc chaque tour environ 3 fois plus rapide, mais sans faire
  converger la boucle.

Pour k = 5, j'ai lancé les orbites de ⟨G, τ⟩ à 10 et 9 zéros, avec 1 h par orbite. 105 des 173 sont
parties, c'est-à-dire les 18 à 10 zéros et 87 des 155 à 9 zéros.
- 19 sont UNSAT. 11 le sont en 2 à 4 tours (33 à 56 s), les 8 autres en 8 à 29 tours (107 à 788 s).
  Avec leurs images par τ, elles couvrent 31 orbites de G et 1 504 des 248 826 supports.
- k5z9_062 a atteint 1 h au tour 51 sans conclure.
- Les 84 autres ont été arrêtées sans conclure, 47 à 1 h et 37 à la main entre le tour 18 et le tour
  46 (consigne d'arrêter ce qui ne converge pas).
- k5z9_098 et k5z9_099 tournent encore (tour 37 à 14 h 30, fin à 1 h, vers 15 h 15).

Aucun run n'a donné FOUND.

### Ce qui ferme, deux lignes ou deux colonnes de même support de poids 3

Pour k = 5, les 19 orbites UNSAT ont toutes deux lignes de Z égales de poids 3, ou deux colonnes
égales de poids 3. Aucune des 84 orbites sans cette propriété n'a fermé. Parmi les 22 orbites qui
l'ont, 19 ont fermé, une a atteint 1 h (k5z9_062) et deux tournent encore. Deux lignes r, s de même
support J de poids 3 donnent, pour chaque j de J, un mot de C1 de poids 4 nul en j, sur {r, s} ∪ J
privé de j. Je n'ai pas de preuve que cela force un mot de D de poids < 16. C'est une observation,
qui n'a servi à écarter aucun support.

Pour k = 4 l'observation ne sert pas, parce que 44 des 57 orbites ont deux colonnes égales de poids 3
(une colonne de poids 3 parmi 4 lignes n'a que 4 supports possibles), et seules 2 ont fermé.

À 8 zéros et moins pour k = 5, 201 orbites de ⟨G, τ⟩ ont une ligne ou une colonne de poids 3 répétée
(liste `$WORK/o7/zeros/q5rep3`). Je ne les ai pas lancées.

### Bilan

Découper par les zéros ne fait pas converger la boucle paresseuse sur les supports génériques. Les
sous-problèmes qui ferment sont ceux qui ont une structure répétée, et ils sont rares (48 des 9 261
supports pour k = 4, 1 504 des 248 826 pour k = 5). Le gros des cas reste au niveau du support plein,
d(D) = 12 à chaque tour et 1 400 à 1 900 mots appris par tour. La piste peut encore servir de
découpage une fois la boucle accélérée par ailleurs, par exemple par le cassage de symétries de la
piste 1, car les 57 orbites de k = 4 sont indépendantes et chaque tour y est 3 fois plus rapide.
