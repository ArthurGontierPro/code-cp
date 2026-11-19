/* dmin.c -- minimum distance (below a bound) of many binary codes of length n <= 128, by two
   disjoint information sets (Brouwer-Zimmermann with two sets, the idea of benchmark/verify/mindist2.c).
   Usage: dmin D [-w] < codes
   Input: one code per block, "code n k" then k lines "HI LO" (hex, bits 64..127 and 0..63 of a
   generator row; the rows need not be independent, k is the number of lines).
   For each code prints one line
     rank R
     minw W        W = the smallest weight of a nonzero word if it is < D, else "minw >=D"
   and, with -w, every word of weight < D found ("word HI LO", possibly twice) between the two lines.
   Method: Gaussian elimination gives an information set S of size R. The rows are reduced again on
   a second information set S' disjoint from S, if one exists. A word of weight < D with at least
   t+1 ones on S and on S' has weight >= 2(t+1); with t = (D-1)/2 every word of weight < D has at
   most t ones on S or on S', so it is the sum of at most t rows of the generator that is the identity
   on S (or on S'). When no disjoint S' exists, all 2^R words are enumerated (Gray code), R <= 40. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef unsigned __int128 u128;
static int popc(u128 x) { return __builtin_popcountll((uint64_t)x) + __builtin_popcountll((uint64_t)(x >> 64)); }
static int n, R, D, t, minw, pw;
static u128 G[2][128];
static void report(u128 w) {
  int c = popc(w);
  if (c < minw) minw = c;
  if (pw && c < D) printf("word %016llx %016llx\n", (unsigned long long)(uint64_t)(w >> 64), (unsigned long long)(uint64_t)w);
}
static void dfs(int g, int start, int depth, u128 w) {
  if (depth) report(w);
  if (depth == t) return;
  for (int i = start; i < R; i++) dfs(g, i + 1, depth + 1, w ^ G[g][i]);
}
/* reduce rows A[0..m) to a basis that is the identity on pivot columns chosen outside `avoid`;
   returns the rank, puts the pivots' mask in *piv */
static int reduce(u128 *A, int m, u128 avoid, u128 *piv) {
  int r = 0; *piv = 0;
  for (int col = 0; col < n && r < m; col++) {
    u128 b = (u128)1 << col;
    if (avoid & b) continue;
    int s = -1;
    for (int i = r; i < m; i++) if (A[i] & b) { s = i; break; }
    if (s < 0) continue;
    u128 tmp = A[s]; A[s] = A[r]; A[r] = tmp;
    for (int i = 0; i < m; i++) if (i != r && (A[i] & b)) A[i] ^= A[r];
    *piv |= b; r++;
  }
  return r;
}
int main(int argc, char **argv) {
  D = atoi(argv[1]); t = (D - 1) / 2; pw = argc > 2 && !strcmp(argv[2], "-w");
  char tag[16]; int k;
  static u128 A[256];
  while (scanf("%15s %d %d", tag, &n, &k) == 3) {
    for (int i = 0; i < k; i++) {
      unsigned long long hi, lo; if (scanf("%llx %llx", &hi, &lo) != 2) return 1;
      A[i] = ((u128)hi << 64) | lo;
    }
    u128 p1, p2;
    R = reduce(A, k, 0, &p1);
    memcpy(G[0], A, sizeof(u128) * R);
    memcpy(A, G[0], sizeof(u128) * R);
    int R2 = reduce(A, R, p1, &p2);   /* pivots outside S: is the complement of S of full rank? */
    minw = 1 << 30;
    printf("rank %d\n", R);
    if (R2 == R) {
      memcpy(G[1], A, sizeof(u128) * R);
      dfs(0, 0, 0, 0); dfs(1, 0, 0, 0);
    } else {
      if (R > 40) { printf("error rank %d without two disjoint information sets\n", R); return 1; }
      u128 w = 0;
      for (uint64_t g = 1; g < ((uint64_t)1 << R); g++) { w ^= G[0][__builtin_ctzll(g)]; report(w); }
    }
    if (minw < D) printf("minw %d\n", minw); else printf("minw >=%d\n", D);
    fflush(stdout);
  }
  return 0;
}
