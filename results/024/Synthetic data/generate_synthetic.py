"""Generate the SYNTHETIC dataset for submission 024 (Shinskey).

NO REAL PARTICIPANT DATA. The real data cannot be shared because parental consent
for sharing was not obtained. This script builds a 22-row dataset from the
published summary statistics only (see synthetic_targets.py). Its purpose is to
let the author run their SPSS syntax and check that the analysis pipeline
reproduces the reported results.

Run:  python generate_synthetic.py      (numpy >= 2, scipy >= 1.11, pandas)
Output: synthetic_data.csv (same folder)

Algorithm (details in SYNTHETIC_DATA_GENERATION.html):
  Step 1  Behavioural delays. Object delays come from Table S1 (by Order). The
          Person delay multiset follows from the SPSS stem-and-leaf plot plus the
          mean and maximum. Every distinct assignment of Person delays to the 22
          (Order, Object-delay) slots is enumerated, and the one(s) reproducing
          all rank statistics are kept. Exactly one exists, up to exchanging
          infants with identical (Order, Object delay).
  Step 2  Row order, failure types and the missing-data pattern are drawn with
          the fixed seed.
  Step 3  The 31 AQS item scores (integers 1..9) are found by simulated
          annealing. The loss is the sum of squared deviations of about 230
          "primary" statistics (item means/SDs, scale variances, alphas, theme
          means/SDs, Spearman rhos) outside their SPSS rounding windows, plus a
          low-weight "secondary" term for the 486 inter-item correlations.
"""
import os
import time
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import synthetic_targets as T

SEED = 20241208
N_3B = int(os.environ.get("SYN_3B", 2_000_000))   # max iterations, stops at an exact solution
N_3C = int(os.environ.get("SYN_3C", 1_000_000))   # max iterations per theme, stops when exact
N_3D = int(os.environ.get("SYN_3D", 2_000_000))   # swap iterations (runs in full)
HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = T.ITEMS
IX = {c: i for i, c in enumerate(ITEMS)}
THEME_NAMES = ["QProxM", "QDiffM", "QAffM", "QSocM", "QEndM"]
TH_IDX = {t: np.array([IX[c] for c in T.THEMES[t]]) for t in THEME_NAMES}


# ----------------------------------------------------------------------------
# Step 1: behavioural delays (deterministic, exhaustive enumeration)
# ----------------------------------------------------------------------------
def behaviour_stats(obj, pers, order):
    d = obj - pers
    nz = d != 0
    ra = rankdata(np.abs(d[nz]))
    rp = rankdata(pers)
    rd = rankdata(d)
    rho = np.corrcoef(rankdata(obj), rp)[0, 1]
    return dict(R1_pers=rp[order == 1].sum(), R1_diff=rd[order == 1].sum(),
                pos=int((d > 0).sum()), neg=int((d < 0).sum()),
                pos_sum=ra[d[nz] > 0].sum(), neg_sum=ra[d[nz] < 0].sum(), rho=rho)


def solve_person_delays():
    obj = np.array(T.OBJ_ORDER1 + T.OBJ_ORDER2, float)
    order = np.array([1] * 11 + [2] * 11)
    vals = sorted(set(T.PERS_VALUES))
    remaining = Counter(T.PERS_VALUES)
    groups = []                                    # (order, object value, size)
    for o, lst in ((1, T.OBJ_ORDER1), (2, T.OBJ_ORDER2)):
        for v, c in sorted(Counter(lst).items()):
            groups.append((o, v, c))

    def multisets(size, start=0):                 # non-decreasing multisets from remaining
        if size == 0:
            yield ()
            return
        for i in range(start, len(vals)):
            v = vals[i]
            if remaining[v] > 0:
                remaining[v] -= 1
                for rest in multisets(size - 1, i):
                    yield (v,) + rest
                remaining[v] += 1

    # Pruning: the Order-1 rank sum of Person delays must equal the SPSS value (120).
    # Mid-ranks of the Person multiset are fixed, so this is checked while building.
    pr = rankdata(np.array(sorted(T.PERS_VALUES), float))
    prank = {v: pr[np.array(sorted(T.PERS_VALUES)) == v][0] for v in vals}
    r1_target = T.MANN_WHITNEY["PersHidDelFail"]["R1"][0]
    last_o1 = max(i for i, g in enumerate(groups) if g[0] == 1)
    candidates = []

    def dfs(gi, acc, rs1):
        if gi == len(groups):
            candidates.append(np.array([x for ms in acc for x in ms], float))
            return
        o, _, size = groups[gi]
        for ms in multisets(size):
            add = sum(prank[x] for x in ms) if o == 1 else 0.0
            if rs1 + add > r1_target or (gi == last_o1 and rs1 + add != r1_target):
                continue
            acc.append(ms)
            dfs(gi + 1, acc, rs1 + add)
            acc.pop()

    dfs(0, [], 0.0)
    n_all = len(candidates)
    tgt = T.MANN_WHITNEY
    keep_rank, keep_all = [], []
    C = np.array(candidates)
    D = obj[None, :] - C                    # cheap vectorised pre-filter: 13 positive / 5 negative
    pre = ((D > 0).sum(1) == 13) & ((D < 0).sum(1) == 5)
    for p in C[pre]:
        s = behaviour_stats(obj, p, order)
        if (s["pos"], s["neg"]) != (13, 5) or s["pos_sum"] != 138.5:
            continue
        if s["R1_pers"] != tgt["PersHidDelFail"]["R1"][0] or s["R1_diff"] != tgt["DelayDiff"]["R1"][0]:
            continue
        keep_rank.append(p)
        if round(s["rho"], 3) == T.SPEARMAN[("ObjHidDelFail", "PersHidDelFail")][0]:
            keep_all.append(p)
    return obj, order, keep_all, dict(n_candidates=n_all, n_rank_ok=len(keep_rank),
                                      n_all_ok=len(keep_all))


# ----------------------------------------------------------------------------
# Step 3 helpers: statistics of an item matrix
# ----------------------------------------------------------------------------
def avg_rank(A):
    """Column-wise average ranks (ties -> mid-rank), identical to SPSS/scipy 'average'."""
    gt = (A[:, None, :] > A[None, :, :]).sum(1)
    eq = (A[:, None, :] == A[None, :, :]).sum(1)
    return gt + (eq + 1) / 2.0


def rank_corr(R):
    Z = R - R.mean(0)
    C = Z.T @ Z
    s = np.sqrt(np.diag(C))
    return C / np.outer(s, s)


class Model:
    """Computes all target statistics of a candidate item matrix and the loss."""

    def __init__(self, missing, obj, pers):
        self.missing = missing                      # bool 22 x 31
        self.n = missing.shape[0]
        incomplete = np.where(missing.any(1))[0]
        self.c20 = np.where(~missing.any(1))[0]
        self.p_b = [r for r in incomplete if missing[r, IX["Q20_End"]]][0]   # misses End
        self.p_a = [r for r in incomplete if r != self.p_b][0]
        self.rows21 = np.array([r for r in range(self.n) if r != self.p_b])
        self.cnt = np.stack([(~missing[:, TH_IDX[t]]).sum(1) for t in THEME_NAMES], 1).astype(float)
        self.cnt[self.cnt == 0] = np.nan
        self.theme_onehot = np.zeros((31, 5))
        for k, t in enumerate(THEME_NAMES):
            self.theme_onehot[TH_IDX[t], k] = 1.0
        self.obj, self.pers = obj, pers
        self.R20 = T.interitem_20()
        self.iu = np.triu_indices(31, 1)
        self.iu5 = np.triu_indices(5, 1)
        self.diff_idx = TH_IDX["QDiffM"]
        self.aff_idx = TH_IDX["QAffM"]
        self.end_idx = TH_IDX["QEndM"]
        self.prox_idx = TH_IDX["QProxM"]
        self.soc_idx = TH_IDX["QSocM"]
        # Spearman layout. 22-sample variables: Prox Diff Aff Soc Obj Pers (cols 0-5);
        # 21-sample variables (QEndM pairs): Prox Diff Aff Soc End Obj Pers (cols 0-6)
        v22 = ["QProxM", "QDiffM", "QAffM", "QSocM", "ObjHidDelFail", "PersHidDelFail"]
        v21 = ["QProxM", "QDiffM", "QAffM", "QSocM", "QEndM", "ObjHidDelFail", "PersHidDelFail"]
        self.sp_pairs = [k for k in T.SPEARMAN if k != ("ObjHidDelFail", "PersHidDelFail")]
        self.sp22 = [(i, (v22.index(a), v22.index(b))) for i, (a, b) in enumerate(self.sp_pairs)
                     if "QEndM" not in (a, b)]
        self.sp21 = [(i, (v21.index(a), v21.index(b))) for i, (a, b) in enumerate(self.sp_pairs)
                     if "QEndM" in (a, b)]
        self.build_targets()

    def build_targets(self):
        P = []           # (target, halfwidth of the printed precision)
        for c in ITEMS:
            m, s = T.ITEM_STATS_20[c]
            P += [(m, .005), (s, .0005)]
        for dct in (T.ITEM_STATS_DIFF22, T.ITEM_STATS_AFF21, T.ITEM_STATS_END21):
            for c, (m, s) in dct.items():
                P += [(m, .005), (s, .0005)]
        for k in ["Overall", "QProxM", "QDiffM", "QAffM", "QSocM", "QEndM"]:
            r = T.RELIAB[k]
            P += [(r["var"], .0005), (r["alpha"], .0005), (r["std_alpha"], .0005)]
        P += [(T.INTERITEM_END21, .0005)]
        for t in THEME_NAMES:
            _, m, s = T.THEME_DESCR[t]
            P += [(m, .00005), (s, .000005)]
        for k in self.sp_pairs:
            P += [(T.SPEARMAN[k][0], .0005)]
        self.p_t = np.array([p[0] for p in P])
        self.p_h = np.array([p[1] for p in P])
        self.p_s = 0.005 * np.maximum(1.0, np.abs(self.p_t))      # smooth-guidance scale
        S = list(self.R20[self.iu]) + list(np.array(T.INTERITEM_DIFF22)[self.iu5]) + \
            list(np.array(T.INTERITEM_AFF21)[self.iu5])
        self.s_t = np.array(S)
        self.n_primary, self.n_secondary = len(P), len(S)

    @staticmethod
    def _cov(M):
        D = M - M.mean(0)
        return D.T @ D / (M.shape[0] - 1)

    @staticmethod
    def _rel(C):
        k = C.shape[0]
        tot = C.sum()
        alpha = k / (k - 1) * (1 - np.trace(C) / tot)
        sd = np.sqrt(np.diag(C))
        R = C / np.outer(sd, sd)
        rbar = (R.sum() - k) / (k * (k - 1))
        return tot, alpha, k * rbar / (1 + (k - 1) * rbar), R

    def theme_means(self, X0):
        """X0 has missing cells = 0; SPSS MEAN() = mean of the available items."""
        return np.round((X0 @ self.theme_onehot) / self.cnt, 10)      # 22 x 5

    def stats(self, X0):
        Xc = X0[self.c20]
        C = self._cov(Xc)
        m = Xc.mean(0)
        sd = np.sqrt(np.diag(C))
        parts = [np.column_stack([m, sd]).ravel()]
        Md = X0[:, self.diff_idx]
        X21 = X0[self.rows21]
        Ma = X21[:, self.aff_idx]
        Me = X21[:, self.end_idx]
        Cd, Ca, Ce = self._cov(Md), self._cov(Ma), self._cov(Me)
        for M, Cx in ((Md, Cd), (Ma, Ca), (Me, Ce)):
            parts.append(np.column_stack([M.mean(0), np.sqrt(np.diag(Cx))]).ravel())
        rel = []
        R = Rd = Ra = None
        for key, Cx in (("Overall", C), ("QProxM", C[np.ix_(self.prox_idx, self.prox_idx)]),
                        ("QDiffM", Cd), ("QAffM", Ca),
                        ("QSocM", C[np.ix_(self.soc_idx, self.soc_idx)]), ("QEndM", Ce)):
            tot, a, sa, Rx = self._rel(Cx)
            rel += [tot, a, sa]
            if key == "Overall":
                R = Rx
            elif key == "QDiffM":
                Rd = Rx
            elif key == "QAffM":
                Ra = Rx
        rel.append(Ce[0, 1] / np.sqrt(Ce[0, 0] * Ce[1, 1]))
        parts.append(np.array(rel))
        TM = self.theme_means(X0)
        th = []
        for k in range(5):
            v = TM[:, k] if k < 4 else TM[self.rows21, 4]
            th += [v.mean(), v.std(ddof=1)]
        parts.append(np.array(th))
        parts.append(self.spearman(TM))
        S = np.concatenate([R[self.iu], Rd[self.iu5], Ra[self.iu5]])
        return np.concatenate(parts), S

    def spearman(self, TM):
        out = np.empty(len(self.sp_pairs))
        M22 = np.column_stack([TM[:, :4], self.obj, self.pers])
        C22 = rank_corr(avg_rank(M22))
        M21 = np.column_stack([TM[self.rows21], self.obj[self.rows21], self.pers[self.rows21]])
        C21 = rank_corr(avg_rank(M21))
        for i, (a, b) in self.sp22:
            out[i] = C22[a, b]
        for i, (a, b) in self.sp21:
            out[i] = C21[a, b]
        return out

    def loss(self, X0, w_primary=20.0, w_secondary=0.05):
        P, S = self.stats(X0)
        excess = np.abs(P - self.p_t) - 0.95 * self.p_h
        out = excess > 0
        if not np.all(np.isfinite(P)):
            return 1e12, 1e12, 0.0, len(P)
        lp = np.sum(out * (1.0 + (np.maximum(excess, 0) / self.p_s) ** 2))
        es = np.maximum(0.0, np.abs(S - self.s_t) - 0.0045) / 0.01
        ls = np.sum(es ** 2)
        return w_primary * lp + w_secondary * ls, lp, ls, int(out.sum())


def window_penalty(P, t, h):
    """1 for every statistic outside its SPSS rounding window, plus a smooth guide term."""
    if not np.all(np.isfinite(P)):
        return 1e12, len(P)
    excess = np.abs(P - t) - 0.95 * h
    out = excess > 0
    s = 0.005 * np.maximum(1.0, np.abs(t))
    return float(np.sum(out * (1.0 + (np.maximum(excess, 0) / s) ** 2))), int(out.sum())


def metropolis(state, propose, loss_fn, rng, n_iter, T0, T1, label, log_every=100_000, stop_at_zero=True):
    """Generic simulated annealing. propose(state) -> list of (index, new_value) or None."""
    cur, nbad, extra = loss_fn(state)
    best, best_state = cur, state.copy()
    t0 = time.time()
    for it in range(n_iter):
        if log_every and it % log_every == 0:
            print(f"  [{label}] it {it:>8}  T={T0 * (T1 / T0) ** (it / n_iter):8.4f}  loss={cur:12.4f}  "
                  f"outside={nbad:3d}  {extra}  {time.time() - t0:5.0f}s", flush=True)
        ch = propose(state)
        if ch is None:
            continue
        Temp = T0 * (T1 / T0) ** (it / n_iter)
        old = [(ix, state[ix]) for ix, _ in ch]
        for ix, v in ch:
            state[ix] = v
        new, nb, ex = loss_fn(state)
        if new <= cur or rng.random() < np.exp((cur - new) / Temp):
            cur, nbad, extra = new, nb, ex
            if cur < best:
                best, best_state = cur, state.copy()
                if stop_at_zero and best == 0.0:
                    break
        else:
            for ix, v in old:
                state[ix] = v
    print(f"  [{label}] done after {it + 1} iterations: best loss {best:.4f}  ({time.time() - t0:.0f}s)", flush=True)
    return best_state, best


def exact_sum_sq(mean, sd, n, dp_mean=2, dp_sd=3):
    """Integer sum S and sum of squares Q reproducing a printed mean/SD (unique for these n)."""
    S = int(round(mean * n))
    Q = int(round((n - 1) * sd * sd + S * S / n))
    assert round(S / n, dp_mean) == round(mean, dp_mean)
    assert round(np.sqrt((Q - S * S / n) / (n - 1)), dp_sd) == round(sd, dp_sd), (mean, sd, n)
    return S, Q


def exact_from_var(var, S, n):
    Q = int(round((n - 1) * var + S * S / n))
    assert round((Q - S * S / n) / (n - 1), 3) == round(var, 3)
    return Q


# ---------------- Step 3a: values of the two incomplete infants ----------------
def solve_partial(model, rng):
    """P_a (misses Q22r_Soc, Q23r_Prox) and P_b (misses Q18r_Soc, Q20-Q31).
    Their Diff/Aff/End items follow exactly from the difference between the 20-case and
    the 21/22-case item sums and sums of squares. Their Prox/Soc totals follow from the
    22-case theme means and SDs."""
    pa, pb = model.p_a, model.p_b
    items = {}
    s20 = {c: exact_sum_sq(*T.ITEM_STATS_20[c], 20) for c in ITEMS}
    for dct, n in ((T.ITEM_STATS_DIFF22, 22), (T.ITEM_STATS_AFF21, 21), (T.ITEM_STATS_END21, 21)):
        for c in dct:
            S, Q = exact_sum_sq(*dct[c], n)
            A, B = S - s20[c][0], Q - s20[c][1]
            if n == 21:                                   # only P_a is added
                assert A * A == B
                items[(pa, c)] = A
            else:                                         # P_a and P_b are added
                sols = [x for x in range(1, 10) if 1 <= A - x <= 9 and x * x + (A - x) ** 2 == B]
                xa = sols[int(rng.integers(len(sols)))]
                items[(pa, c)], items[(pb, c)] = xa, A - xa
    # Prox: P_a answers 8 items (sum sa), P_b 4 items (sum sb); Soc: P_a 9 (sum s9), P_b 5 (s5)
    S_prox = sum(s20[c][0] for c in T.THEMES["QProxM"])
    Q_prox = exact_from_var(T.RELIAB["QProxM"]["var"], S_prox, 20)
    S_soc = sum(s20[c][0] for c in T.THEMES["QSocM"])
    Q_soc = exact_from_var(T.RELIAB["QSocM"]["var"], S_soc, 20)

    def theme_ok(name, S20, Q20, k, extra):            # extra = [(sum, n_items), ...]
        vals_sum = S20 / k + sum(s / n for s, n in extra)
        vals_sq = Q20 / k ** 2 + sum((s / n) ** 2 for s, n in extra)
        N = 20 + len(extra)
        m = vals_sum / N
        sd = np.sqrt((vals_sq - vals_sum ** 2 / N) / (N - 1))
        _, tm, ts = T.THEME_DESCR[name]
        return round(m, 4) == tm and round(sd, 5) == ts

    prox = [(sa, sb) for sa in range(8, 73) for sb in range(4, 37)
            if theme_ok("QProxM", S_prox, Q_prox, 9, [(sa, 8), (sb, 4)])]
    soc = [(s9, s5) for s9 in range(9, 82) for s5 in range(5, 46)
           if theme_ok("QSocM", S_soc, Q_soc, 10, [(s9, 9), (s5, 5)])]
    sa, sb = prox[int(rng.integers(len(prox)))]
    s9, s5 = soc[int(rng.integers(len(soc)))]
    tot = {(pa, "QProxM"): sa, (pb, "QProxM"): sb, (pa, "QSocM"): s9, (pb, "QSocM"): s5,
           (pb, "QAffM"): None}
    # P_b's Aff total (4 items): QAffM mean -> 22*M - (21-case total)/5, times 4
    S_aff21 = sum(exact_sum_sq(*T.ITEM_STATS_AFF21[c], 21)[0] for c in T.THEMES["QAffM"])
    tot[(pb, "QAffM")] = int(round((22 * T.THEME_DESCR["QAffM"][1] - S_aff21 / 5) * 4))
    info = dict(prox_options=prox, soc_options=soc, prox=(sa, sb), soc=(s9, s5),
                aff_pb=tot[(pb, "QAffM")], items=items)
    return items, tot, info


# ---------------- Step 3b: theme totals of the 20 complete infants ----------------
def stage_3b(model, items_p, rng, n_iter):
    pa, pb = model.p_a, model.p_b
    c20 = model.c20
    s20 = {c: exact_sum_sq(*T.ITEM_STATS_20[c], 20) for c in ITEMS}
    S = np.array([sum(s20[c][0] for c in T.THEMES[n]) for n in THEME_NAMES], float)
    tot_p = {n: (sum(items_p.get((pa, c), 0) for c in T.THEMES[n]),
                 sum(items_p.get((pb, c), 0) for c in T.THEMES[n])) for n in THEME_NAMES}
    # integer sum-of-squares targets for the C20 theme totals (from the scale variances)
    Q = np.zeros(5)
    Q[0] = exact_from_var(T.RELIAB["QProxM"]["var"], S[0], 20)
    Q[3] = exact_from_var(T.RELIAB["QSocM"]["var"], S[3], 20)
    a, b = tot_p["QDiffM"]
    Q[1] = exact_from_var(T.RELIAB["QDiffM"]["var"], S[1] + a + b, 22) - a * a - b * b
    a, _ = tot_p["QAffM"]
    Q[2] = exact_from_var(T.RELIAB["QAffM"]["var"], S[2] + a, 21) - a * a
    a, _ = tot_p["QEndM"]
    Q[4] = exact_from_var(T.RELIAB["QEndM"]["var"], S[4] + a, 21) - a * a
    Q_all = exact_from_var(T.RELIAB["Overall"]["var"], S.sum(), 20)
    k = np.array([len(T.THEMES[n]) for n in THEME_NAMES], float)
    sp_t = np.array([T.SPEARMAN[p][0] for p in model.sp_pairs])
    sp_h = np.full(len(sp_t), .0005)
    Tfull = np.zeros((22, 5))                              # partial-person totals are fixed
    for j, n in enumerate(THEME_NAMES):
        Tfull[pa, j], Tfull[pb, j] = model.partial_tot[n]

    # Phase A: for each theme, an integer multiset of 20 totals in [k, 9k] with the exact
    # sum S_j and sum of squares Q_j (moves: transfer one point between two infants).
    Tc = np.zeros((20, 5))
    for j in range(5):
        lo, hi = k[j], 9 * k[j]
        v = np.clip(np.rint(rng.normal(S[j] / 20, 0.15 * S[j] / 20, 20)), lo, hi)
        while v.sum() != S[j]:
            i = int(rng.integers(20))
            step = 1 if v.sum() < S[j] else -1
            if lo <= v[i] + step <= hi:
                v[i] += step

        def lossA(v, j=j):
            d = abs((v ** 2).sum() - Q[j])
            return d / 2, int(d > 0), ""

        def propA(v, lo=lo, hi=hi):
            p, q = rng.integers(20, size=2)
            if p == q or v[p] + 1 > hi or v[q] - 1 < lo:
                return None
            return [(p, v[p] + 1), (q, v[q] - 1)]

        v, bA = metropolis(v, propA, lossA, rng, 200_000, 2.0, 0.01, f"3b multiset {THEME_NAMES[j]}", log_every=0)
        assert bA == 0, "no exact multiset found"
        Tc[:, j] = v

    # Phase B: assign the values to infants. Swaps within a theme column keep S_j and Q_j;
    # the loss is the Spearman windows plus the exact Overall sum of squares (row totals).
    wq = {"w": 1 / 2000}                                     # B1: rhos first; B2: exact Q_overall

    def loss(Tc):
        dq = abs((Tc.sum(1) ** 2).sum() - Q_all)
        Tfull[c20] = Tc
        TM = np.round(Tfull / model.cnt, 10)
        lp, nb = window_penalty(model.spearman(TM), sp_t, sp_h)
        return dq * wq["w"] + 3 * lp, nb + int(dq > 0), f"|dQ_overall|={dq:.0f} rho-outside={nb}"

    def propose(Tc):
        j = int(rng.integers(5))
        u = rng.random()
        if u < 0.55:                                         # swap with a rank neighbour (fine step)
            p = int(rng.integers(20))
            col = Tc[:, j]
            higher = col[col > col[p]]
            lower = col[col < col[p]]
            if rng.random() < 0.5 and len(higher):
                nb_val = higher.min()
            elif len(lower):
                nb_val = lower.max()
            else:
                return None
            qs = np.where(col == nb_val)[0]
            q = int(qs[rng.integers(len(qs))])
            return [((p, j), Tc[q, j]), ((q, j), Tc[p, j])]
        if u < 0.85:                                         # swap two random infants (coarse step)
            p, q = rng.integers(20, size=2)
            if p == q or Tc[p, j] == Tc[q, j]:
                return None
            return [((p, j), Tc[q, j]), ((q, j), Tc[p, j])]
        # change the multiset but keep S_j and Q_j: p+1, q-1, r-1, s+1 with t_q+t_r-t_p-t_s = 2
        p, q, r = rng.choice(20, 3, replace=False)
        need = Tc[q, j] + Tc[r, j] - Tc[p, j] - 2
        cand = [s for s in range(20) if s not in (p, q, r) and Tc[s, j] == need]
        if not cand:
            return None
        s = cand[int(rng.integers(len(cand)))]
        new = {p: Tc[p, j] + 1, q: Tc[q, j] - 1, r: Tc[r, j] - 1, s: Tc[s, j] + 1}
        if q == r or any(x < k[j] or x > 9 * k[j] for x in new.values()):
            return None
        return [((i, j), x) for i, x in new.items()]

    Tc, _ = metropolis(Tc, propose, loss, rng, n_iter, 3.0, 0.005, "3b totals/B1 rhos", log_every=200_000)
    wq["w"] = 0.5
    return metropolis(Tc, propose, loss, rng, n_iter, 0.5, 0.005, "3b totals/B2 exact", log_every=200_000)


# ---------------- Step 3c: C20 items within each theme ----------------
def stage_3c(model, Tc, rng, n_iter):
    """Fill the 20 x k item block of each theme: row sums = Step-3b totals, column sums and
    sums of squares = the exact integers implied by the 20-case item means/SDs."""
    Xc = np.zeros((20, 31))
    total_best = 0.0
    for jt, name in enumerate(THEME_NAMES):
        idx = TH_IDX[name]
        cols = T.THEMES[name]
        k = len(cols)
        SQ = np.array([exact_sum_sq(*T.ITEM_STATS_20[c], 20) for c in cols], float)
        St, Qt = SQ[:, 0], SQ[:, 1]

        def loss(B, St=St, Qt=Qt):
            ds = np.abs(B.sum(0) - St).sum()
            dq = np.abs((B ** 2).sum(0) - Qt).sum()
            return 2 * ds + dq / 2, int((ds > 0) + (dq > 0)), ""

        B = np.ones((20, k))
        w = np.maximum(St / 20 - 0.9, 0.05)
        for p in range(20):
            rem = int(Tc[p, jt] - k)
            while rem > 0:
                pr = w * (B[p] < 9)
                j = rng.choice(k, p=pr / pr.sum())
                B[p, j] += 1
                rem -= 1

        def propose(B, k=k):
            p = int(rng.integers(20))
            j, l = rng.integers(k, size=2)
            if j == l:
                return None
            if rng.random() < 0.5:                          # move a point within one infant
                if B[p, j] >= 9 or B[p, l] <= 1:
                    return None
                return [((p, j), B[p, j] + 1), ((p, l), B[p, l] - 1)]
            q = int(rng.integers(20))                       # rectangle: keeps row and column sums
            if q == p or B[p, j] >= 9 or B[p, l] <= 1 or B[q, j] <= 1 or B[q, l] >= 9:
                return None
            return [((p, j), B[p, j] + 1), ((p, l), B[p, l] - 1), ((q, j), B[q, j] - 1), ((q, l), B[q, l] + 1)]

        B, best = metropolis(B, propose, loss, rng, n_iter, 2.0, 0.01, f"3c {name}", log_every=0)
        total_best += best
        Xc[:, idx] = B
    return Xc, total_best


# ---------------- Step 3d: theme-total-preserving swaps (std. alphas, inter-item r) ----------------
def stage_3d(model, X, rng, n_iter):
    """Swaps between two complete infants on 2-3 items of one theme whose value changes cancel.
    This keeps every item's multiset (means, SDs), every infant's theme totals (theme means,
    SDs, scale variances, alphas, Spearman rhos). Only the inter-item correlations change."""
    c20 = model.c20
    r21 = model.rows21
    t_std = np.array([T.RELIAB[k]["std_alpha"] for k in ["Overall", "QProxM", "QDiffM", "QAffM", "QSocM"]])
    h_std = np.full(5, .0005)
    prox, soc = TH_IDX["QProxM"], TH_IDX["QSocM"]

    def std_alpha(R):
        k = R.shape[0]
        rbar = (R.sum() - k) / (k * (k - 1))
        return k * rbar / (1 + (k - 1) * rbar)

    def corr(M):
        D = M - M.mean(0)
        C = D.T @ D
        s = np.sqrt(np.diag(C))
        return C / np.outer(s, s)

    def loss(X):
        R = corr(X[c20])
        Rd = corr(X[:, model.diff_idx])
        Ra = corr(X[np.ix_(r21, model.aff_idx)])
        P = np.array([std_alpha(R), std_alpha(R[np.ix_(prox, prox)]), std_alpha(Rd), std_alpha(Ra),
                      std_alpha(R[np.ix_(soc, soc)])])
        lp, nb = window_penalty(P, t_std, h_std)
        S = np.concatenate([R[model.iu], Rd[model.iu5], Ra[model.iu5]])
        es = np.maximum(0.0, np.abs(S - model.s_t) - 0.0045) / 0.01
        ls = float(np.sum(es ** 2))
        mad = float(np.mean(np.abs(S - model.s_t)))
        return 20.0 * lp + 0.05 * ls, nb, f"secondary={ls:9.2f} mean|dr|={mad:.4f}"

    groups = [TH_IDX[n] for n in THEME_NAMES]
    gw = np.array([len(g) for g in groups], float)
    gw /= gw.sum()

    def propose(X):
        g = groups[rng.choice(5, p=gw)]
        p, q = c20[rng.integers(20, size=2)]
        if p == q:
            return None
        n_it = 2 if (len(g) < 3 or rng.random() < 0.6) else 3
        js = rng.choice(g, n_it, replace=False)
        delta = X[q, js] - X[p, js]
        if delta.sum() != 0 or not delta.any():
            return None
        ch = []
        for j in js:
            ch += [((p, j), X[q, j]), ((q, j), X[p, j])]
        return ch

    return metropolis(X, propose, loss, rng, n_iter, 3.0, 0.002, "3d swaps", log_every=200_000,
                      stop_at_zero=False)


def fill_partial_free_items(model, X, items_p, tot, rng):
    """Items of the incomplete infants that no published statistic pins down individually
    (only their theme sum is fixed): random integers 1-9 with the required sum."""
    for (p, name), s in tot.items():
        cols = [c for c in T.THEMES[name] if not model.missing[p, IX[c]] and (p, c) not in items_p]
        v = np.ones(len(cols))
        rem = int(s - len(cols))
        assert 0 <= rem <= 8 * len(cols)
        while rem > 0:
            j = int(rng.integers(len(cols)))
            if v[j] < 9:
                v[j] += 1
                rem -= 1
        for c, x in zip(cols, v):
            X[p, IX[c]] = x
    for (p, c), x in items_p.items():
        X[p, IX[c]] = x
    return X



def main():
    rng = np.random.default_rng(SEED)

    # ---- Step 1
    obj, order, sols, info = solve_person_delays()
    print("Step 1: candidate Person-delay assignments:", info)
    assert len(sols) >= 1
    pers = sols[int(rng.integers(len(sols)))]

    # ---- Step 2: random row order (IDs), failure types, missing-data pattern
    perm = rng.permutation(22)
    obj, pers, order = obj[perm], pers[perm], order[perm]
    obj_ft = np.zeros(22, int)
    obj_ft[rng.choice(22, 11, replace=False)] = 1             # 11 no-search (0) / 11 incorrect (1)
    pers_ft = np.zeros(22, int)
    pers_ft[rng.choice(22, 4, replace=False)] = 1             # 18 no-search (0) / 4 incorrect (1)
    p_a, p_b = rng.choice(22, 2, replace=False)
    missing = np.zeros((22, 31), bool)
    # P_b: questionnaire stops after Q19 (Q20-Q31 missing) and Q18 skipped.
    #  -> Soc 5/10, Prox 4/9, Aff 4/5, End 0/2, Diff 5/5 answered (the only
    #     pattern consistent with all published Ns and theme means; see HTML)
    for c in ["Q18r_Soc"] + ITEMS[19:]:
        missing[p_b, IX[c]] = True
    # P_a: one Soc and one Prox item skipped (adjacent items Q22, Q23)
    for c in ["Q22r_Soc", "Q23r_Prox"]:
        missing[p_a, IX[c]] = True

    # ---- Step 3: AQS items
    model = Model(missing, obj, pers)
    items_p, tot, pinfo = solve_partial(model, rng)
    print("Step 3a: incomplete infants:", {k: v for k, v in pinfo.items() if k != "items"})
    model.partial_tot = {}
    for n in THEME_NAMES:
        a = sum(items_p.get((model.p_a, c), 0) for c in T.THEMES[n]) + (tot.get((model.p_a, n)) or 0)
        b = sum(items_p.get((model.p_b, c), 0) for c in T.THEMES[n]) + (tot.get((model.p_b, n)) or 0)
        model.partial_tot[n] = (a, b)
    for attempt in range(1, 6):
        print(f"Step 3b: theme totals of the 20 complete infants (attempt {attempt})")
        Tc, b1 = stage_3b(model, items_p, rng, N_3B)
        if b1 > 0:
            continue
        print("Step 3c: items within themes")
        Xc, b2 = stage_3c(model, Tc, rng, N_3C)
        if b2 == 0:
            break
    else:
        raise RuntimeError("no exact solution found; increase SYN_3B / SYN_3C")
    X0 = np.zeros((22, 31))
    X0[model.c20] = Xc
    X0 = fill_partial_free_items(model, X0, items_p, tot, rng)
    X0[missing] = 0.0
    print(f"Step 3d: total-preserving swaps ({N_3D} iterations)")
    Xb, _ = stage_3d(model, X0, rng, N_3D)
    total, lp, ls, nbad = model.loss(Xb)
    print(f"final check: primary statistics outside their SPSS window: {nbad} of {model.n_primary}; "
          f"secondary loss {ls:.3f}")

    # ---- assemble
    X = Xb.copy()
    X[missing] = np.nan
    df = pd.DataFrame({"ID": np.arange(1, 23), "Order": order,
                       "ObjHidDelFail": obj.astype(int), "PersHidDelFail": pers.astype(int),
                       "ObjFailType": obj_ft, "PersFailType": pers_ft})
    for j, c in enumerate(ITEMS):
        df[c] = pd.array([None if np.isnan(v) else int(v) for v in X[:, j]], dtype="Int64")
    tm = model.theme_means(Xb)
    for k, t in enumerate(THEME_NAMES):
        df[t] = np.round(tm[:, k], 6)
    # Overall 31-item composite (sum); only defined when all 31 items are present
    df["AQSOverall"] = [float(np.nansum(X[r])) if not missing[r].any() else np.nan for r in range(22)]
    out = os.path.join(HERE, "synthetic_data.csv")
    df.to_csv(out, index=False, na_rep="")
    print("wrote", out)


if __name__ == "__main__":
    main()
