% o7.mzn -- Feulner-Nebe, order 7: no code D = φ0(E) ⊕ φ1(C1) ⊕ φ2(C1⊥) of length 70 with d >= 16.
% See scripts/o7.py for the construction and scripts/o7cegar.py for the loop that writes the data.
%
% Unknown: C1 = row space of [I_k | M] over F8, M a k x (10-k) matrix. Each entry of M is an
% element of K1 = e1·F2[x]/(x^7-1) ≅ F8, written by 3 bits on the F2-basis e1, x·e1, x^2·e1 (so
% the entry 1 of F8 is the bits 1,0,0). The data fix the normalization (some entries equal to 1,
% some nonzero) and give nW codewords of D as functions of M: a word is fixed by its coefficients
% (on the 4 rows of φ0(E), the k rows of C1, the 10-k rows of C1⊥), and each of its 70 bits is then
% a constant XOR a sum of bits of M. The constraint says that each such word has weight >= wd.
% Each of these constraints holds for every true code, whatever M is, so UNSAT means that no M
% (with the normalization) gives d(D) >= wd.
int: k;
int: nb = 3 * k * (10 - k);                  % bits of M, numbered 1..nb (scripts/o7cegar.py)
array[1..nb] of var bool: mb;
set of int: ONE;                              % bits forced to 1
set of int: ZERO;                             % bits forced to 0
int: nNZ;                                     % entries that must be nonzero: their 3 bits
array[1..nNZ, 1..3] of int: NZ;
constraint forall(i in ONE)(mb[i]) /\ forall(i in ZERO)(not mb[i]);
constraint forall(t in 1..nNZ)(mb[NZ[t, 1]] \/ mb[NZ[t, 2]] \/ mb[NZ[t, 3]]);

% TOPS = true: the scaling normalization for any k. Scaling row r of C1 and cycle r back, and
% scaling cycle k+j, multiply M[r][j] by α_r β_j for any α, β in F8*. So we may ask that the top
% nonzero entry of each column of M be 1, then (rows top to bottom) that the leftmost nonzero entry
% of row r that is not a column top be 1: rescaling the columns topped in row r changes only lower rows.
bool: TOPS;
int: nr = k; int: ncol = 10 - k;
array[1..nr, 1..ncol] of var bool: nz = array2d(1..nr, 1..ncol,
  [mb[3 * ((r - 1) * ncol + j - 1) + 1] \/ mb[3 * ((r - 1) * ncol + j - 1) + 2] \/ mb[3 * ((r - 1) * ncol + j - 1) + 3] | r in 1..nr, j in 1..ncol]);
predicate is_one(int: r, int: j) = mb[3 * ((r - 1) * ncol + j - 1) + 1] /\ not mb[3 * ((r - 1) * ncol + j - 1) + 2] /\ not mb[3 * ((r - 1) * ncol + j - 1) + 3];
array[1..nr, 1..ncol] of var bool: top = array2d(1..nr, 1..ncol,
  [nz[r, j] /\ forall(r2 in 1..r - 1)(not nz[r2, j]) | r in 1..nr, j in 1..ncol]);
constraint TOPS -> forall(r in 1..nr, j in 1..ncol)(
  (top[r, j] -> is_one(r, j)) /\
  ((nz[r, j] /\ not top[r, j] /\ forall(j2 in 1..j - 1)(not nz[r, j2] \/ top[r, j2])) -> is_one(r, j)));

int: wd;                                      % 16
int: nW;                                      % words
int: nT;                                      % (word, bit) terms with at least one variable
array[1..nW + 1] of int: WS;                  % the terms of word w are WS[w] .. WS[w+1]-1
array[1..nT] of set of int: TS;               % the bits of M it XORs
array[1..nT] of bool: TC;                     % its constant
array[1..nW] of int: WC;                      % weight of the constant bits of each word
int: ENC;                                     % 1: XOR chains; 2: sums (Σ bits = 2y + bit)
array[1..nT] of var bool: tb;
constraint forall(t in 1..nT)(
  if ENC = 1 then array_bool_xor([not tb[t]] ++ [mb[i] | i in TS[t]] ++ (if TC[t] then [true] else [] endif))
  else let { var 0..(card(TS[t]) + 1) div 2: y } in
       sum(i in TS[t])(bool2int(mb[i])) + bool2int(TC[t]) = 2 * y + bool2int(tb[t]) endif);
constraint forall(w in 1..nW)(WC[w] + sum(t in WS[w]..WS[w + 1] - 1)(bool2int(tb[t])) >= wd);

solve :: bool_search(mb, input_order, indomain_max) satisfy;
output ["M = \(mb);\n"];
