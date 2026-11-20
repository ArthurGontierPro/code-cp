# État courant

À mettre à jour en fin de session. L'historique jour par jour est dans `STATUS.md` et `RESULTS.md`.

## Au 19/11, nuit

Ce qui tourne sur le nœud pour codes-cp, ce sont deux boucles R4 d'ordre 7 (`notes/r4-order7.md`),
chacune dans un scope systemd à 32 Go, sous `$WORK/o7` : `o7-k4frob` et `o7-k5frob` (`o7-k4m` et
`o7-k5m` se sont arrêtées vers 23 h, voir la note).
Le journal de chaque tour est dans `$WORK/o7/<nom>.log`, les PID dans `<nom>.pid`. On les arrête par
`systemctl --user stop o7-<nom>.scope`. La seconde passe du benchmark est finie.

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
- Les nœuds par seconde sur le même arbre (base, XOR, mesurés le 20/11 sur le nœud presque vide) :
  Gecode 189 000 à 225 000, Chuffed 183 000 à 212 000, GCS 57 000 à 63 000, baguette b403e28 1 820 à
  3 430 avec `--no-proof` et 1 220 à 1 840 avec preuve. La preuve rend baguette 1,5 à 1,9 fois plus
  lent sur les XOR, et 1,03 à 1,16 fois sur les sommes. Le profil sans preuve n'a pas de point chaud
  (moteur 40 %, propagateur PB des deux bornes de poids 17 %, appels de fermetures 8 %, GC 6 %,
  clauses 6 %, hachage de littéraux 5 %). Sur les sommes sans symétrie, ses 23 298 contraintes PB
  apprises, toutes gardées, tournent 8 631 fois par nœud (13 nœuds par seconde). Attention :
  baguette écrit une preuve par défaut, et il faut `--no-proof` pour s'en passer. Les mesures du 19/11
  « sans preuve » en écrivaient une.
- R4, ordre 7 (`notes/r4-order7.md`). D0 = E est fixé (lemme 4.1 de Feulner et Nebe), et on travaille
  sur le code D de longueur 70. Le cas k = 3 est exclu par énumération (7 200 M normalisées,
  toutes d(D) = 8, la ligne k = 3 du tableau I) et par CP (UNSAT à la racine). Un mot de poids 12
  (E sur deux paires plus un mot de poids 4 de C1⊥) fixe l'ensemble d'information pour k = 4 et 5.

### Fait dans la nuit du 19/11

- La seconde passe du benchmark (232 runs d'1 h, aucune réponse fausse), dans `benchmark/README.md`.
  En 1 h, qr72_min est prouvé par les MILP, QR80 sans symétrie par CryptoMiniSat seul, et QR104
  par personne. Mesure à part : sur rand80s3_w9, Gecode finit avec 93 000 échecs par seconde,
  Chuffed n'a pas fini avec 28 000, et il ne fait aucun retour arrière non chronologique.
- R4, k = 3 certifié. Le dernier tour (84 395 mots, normalisation TOPS) est UNSAT pour Chuffed et
  pour baguette b403e28 (17 nœuds), et VeriPB vérifie la preuve de 2,7 Mo en 1 s. La raison tient en
  une ligne : pour k ≤ 3, quatre colonnes de [I | M] sont toujours liées, donc C1⊥ a un mot sur
  toute réunion de deux paires de E, et D a un mot de poids ≤ 12.
- R4, k = 4 et 5 : la boucle paresseuse ne converge pas en quelques heures. Les chiffres et les
  pistes sont dans `notes/r4-order7.md`.

### Fait le 20/11

- dejavu (`notes/dejavu-plan.md`) : détection sur le `.opb`, brisure par chaîne de stabilisateurs
  prouvée par `dom` et vérifiée (Hamming, Golay, QR32, QR48 ; QR48 poids ≤ 8 de 1 220 s à 48 s),
  recensement du benchmark, campagne `phase1-dv`, jalon M15-symmetry dans baguette.
- R4, trois pistes pour k = 4 et 5, aucune ne ferme. Piste 1 (lex sur les exposants, cas sans zéro) :
  d(D) reste 12 après 43 et 59 tours. Piste 2 (familles de mots ajoutées d'avance) : la classe
  (2, 4, 2) touche presque toutes les M mais compte 2,5 millions de vecteurs, et les familles
  essayées ne changent rien. Piste 3 (motifs de zéros) : 2 orbites sur 57 fermées pour k = 4, 19 sur
  105 lancées pour k = 5. Toutes les orbites fermées de k = 5 ont deux lignes ou deux colonnes
  égales de poids 3 dans le motif, une observation non démontrée.

### Reste à faire

1. R4 ordre 7, k = 4 et 5 : lire où en sont les boucles. Si aucune n'a fini, choisir une des pistes de
   `notes/r4-order7.md` (casser le groupe d'ordre 384, ajouter d'avance le type de mot dominant,
   découper par le motif des zéros de M).
2. La normalisation TOPS et le choix de l'ensemble d'information ne sont pas dans la preuve de k = 3.
   Les justifier par dominance, comme la piste 7, si le résultat doit être certifié de bout en bout.
3. Fait le 20/11 : les mesures et cinq pistes sont dans le WORKLOG de baguette (section « codes-cp
   measurements with b403e28, and leads, 2026-11-20 », commit `45e21a6` dans `/cluster/arthur/baguette`,
   pas poussé).
4. GaussMaxHS (MaxSAT avec XOR natifs), si une licence CPLEX est disponible.
5. Si on le veut, relancer la certification P48 avec baguette b403e28 ou plus récent.

### Questions ouvertes

- Comparer Gauss et les sommes dans baguette sur le même modèle. La session parité de baguette
  (M12-parity-T1, branche `wave49-parity`) refait sa mesure sur le modèle orbite.
