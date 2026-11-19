# État courant

À mettre à jour en fin de session. L'historique jour par jour est dans `STATUS.md` et `RESULTS.md`.

## Au 19/11, nuit

Ce qui tourne sur le nœud pour codes-cp :
- la seconde passe du benchmark (232 runs d'1 h, 92 à la fois), lancée vers 18 h. Le PID du
  lanceur est dans `benchmark/results/phase1-p2/pid`, les `.res` vont dans
  `benchmark/results/phase1-p2/`, et la liste des runs est `$WORK/benchmark/phase1-pass2-jobs.tsv` ;
- `$WORK/o7/launch.sh` (PID dans `$WORK/o7/launch.pid`), qui lancera les boucles R4 k = 4 et 5
  dès que le benchmark laissera au plus 90 runs (`notes/r4-order7.md`).

### Fait le 19/11

- Le benchmark, phase 1, première passe : 115 instances (P1 distance minimale, P3 existence de codes),
  27 configurations de solveurs, 2 687 runs de 10 min, sans preuve. Aucune réponse fausse. Les
  résultats sont dans `benchmark/results/phase1-p1/` (sur `/cluster`), lus avec `benchmark/run/score.py` et
  `benchmark/run/best.py`. En bref :
  - P1 décision : CryptoMiniSat (60 sur 64) puis Kissat, CaDiCaL, RoundingSat et SCIP (57), Gurobi,
    HiGHS ; les solveurs CP entre 42 et 50 ; baguette 39 (sommes) et 36 (XOR).
  - P1 optimisation : Gurobi n'est battu par aucun solveur MaxSAT, et il trouve les mots plus vite que
    RoundingSat, qui prouve mieux les UNSAT.
  - P3 : la brisure de symétrie de l'article AAAI-26 fait presque tout (Kissat 30 sur 32 avec, 15 sans).
  - baguette avec ses options M10 (`baguette-act`) ne fait pas mieux que par défaut (40 et 31). L'écart
    avec Gecode, qui n'apprend rien, vient du coût de propagation par nœud.
- La chaîne de dominance (`dom/`) : preuves fusionnées vérifiées pour Hamming, Golay et QR48.
- Le rapport `dom/report.md` (anglais, provisoire) sur QR48 et pourquoi baguette y apprend mieux avec
  les sommes.
- Deux pistes ajoutées à la roadmap de baguette (M13-codes-leads) : une relaxation linéaire comme étape
  de presolve, la détection de symétries.

### Fait le 19/11 au soir

- `dom/report.md`, version du soir. Les cases qui tournaient sont remplies, baguette b403e28 est
  ajouté dans ses trois réglages (4.7), les gros codes QR en SAT aussi (4.8), et la classification
  des 588 lignes apprises est complète (5.3, 300 lignes demandent un arrondi).
- Une correction dans ce rapport. Chuffed compte ses décisions, et GCS ses nœuds. Gecode donne les
  deux compteurs sur le même modèle (108 699 nœuds, 54 350 échecs). Chuffed parcourt donc l'arbre
  de GCS, et son apprentissage n'élague presque rien sous la recherche fixe. La version précédente
  disait qu'il en élaguait la moitié.
- Les nœuds par seconde sur le même arbre (base, XOR, mesurés un run après l'autre) : Gecode
  190 000 à 224 000, Chuffed 180 000 à 211 000, GCS 55 000 à 62 000, baguette b403e28 960 à 1 650.
  La preuve ne coûte rien de mesurable. Le profil de baguette n'a pas de point chaud (moteur 30 %,
  hachage et comparaison de littéraux 15 % sans preuve, propagateur PB des deux bornes de poids
  11 %, GC 10 %, clauses 4 %). Sur les sommes sans symétrie, ses 23 298 contraintes PB apprises,
  toutes gardées, tournent 8 631 fois par nœud (13 nœuds par seconde).
- R4, ordre 7 (`notes/r4-order7.md`). D0 = E est fixé (lemme 4.1 de Feulner et Nebe), et on travaille
  sur le code D de longueur 70. Le cas k = 3 est exclu par énumération (7 200 M normalisées,
  toutes d(D) = 8, la ligne k = 3 du tableau I) et par CP (UNSAT à la racine). Un mot de poids 12
  (E sur deux paires plus un mot de poids 4 de C1⊥) fixe l'ensemble d'information pour k = 4 et 5.

### Reste à faire

1. R4 ordre 7, k = 4 et 5 : suivre les boucles paresseuses. Si elles convergent, refaire le dernier
   tour avec baguette ou GCS pour une preuve VeriPB. Sinon, regarder combien de mots chaque tour
   ajoute et aplatir directement en FlatZinc (l'aplatissement MiniZinc prend 140 s pour 5 000 mots).
2. Lire la seconde passe du benchmark (`run/score.py results/phase1-p2 3600`, `run/best.py`) et
   l'ajouter à `benchmark/README.md`.
3. Signaler à baguette (WORKLOG, Cross-session requests) les nœuds par seconde et le profil
   ci-dessus. Pas fait cette nuit, parce que c'est un fichier d'un autre dépôt.
4. GaussMaxHS (MaxSAT avec XOR natifs), si une licence CPLEX est disponible.
5. Si on le veut, relancer la certification P48 avec baguette b403e28 ou plus récent.

### Questions ouvertes

- Comparer Gauss et les sommes dans baguette sur le même modèle. La session parité de baguette
  (M12-parity-T1, branche `wave49-parity`) refait sa mesure sur le modèle orbite.
