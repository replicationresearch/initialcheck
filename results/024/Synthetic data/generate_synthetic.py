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
from scipy.stats import norm, rankdata, t as t_dist

import synthetic_targets as T

SEED = 20241208
N_3B = int(os.environ.get("SYN_3B", 2_000_000))   # max iterations, stops at an exact solution
N_3C = int(os.environ.get("SYN_3C", 1_000_000))   # max iterations per theme, stops when exact
N_3D = int(os.environ.get("SYN_3D", 1_000_000))   # swap iterations (runs in full)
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

    # Pruning: the Order-1 rank sum of Person delays must equal the SPSS value (120),
    # and the paired differences must yield 13 positive (Obj > Pers) and 5 negative (Obj < Pers).
    # Mid-ranks of the Person multiset are fixed, so both are checked while building.
    pr = rankdata(np.array(sorted(T.PERS_VALUES), float))
    prank = {v: pr[np.array(sorted(T.PERS_VALUES)) == v][0] for v in vals}
    r1_target = T.MANN_WHITNEY["PersHidDelFail"]["R1"][0]
    last_o1 = max(i for i, g in enumerate(groups) if g[0] == 1)
    last_g = len(groups) - 1
    candidates = []

    def dfs(gi, acc, rs1, pos, neg):
        if gi == len(groups):
            candidates.append(np.array([x for ms in acc for x in ms], float))
            return
        o, obj_val, size = groups[gi]
        for ms in multisets(size):
            add = sum(prank[x] for x in ms) if o == 1 else 0.0
            if rs1 + add > r1_target or (gi == last_o1 and rs1 + add != r1_target):
                continue
            pos_add = sum(1 for x in ms if obj_val > x)
            neg_add = sum(1 for x in ms if obj_val < x)
            npos, nneg = pos + pos_add, neg + neg_add
            if npos > 13 or nneg > 5 or (gi == last_g and (npos != 13 or nneg != 5)):
                continue
            acc.append(ms)
            dfs(gi + 1, acc, rs1 + add, npos, nneg)
            acc.pop()

    dfs(0, [], 0.0, 0, 0)
    n_all = len(candidates)
    tgt = T.MANN_WHITNEY
    keep_rank, keep_all = [], []
    C = np.array(candidates)
    D = obj[None, :] - C                    # cheap vectorised pre-filter: 13 positive / 5 negative
    pre = ((D > 0).sum(1) == 13) & ((D < 0).sum(1) == 5)
    for p in C[pre]:
        d = obj - p
        nz = d != 0
        if rankdata(np.abs(d[nz]))[d[nz] > 0].sum() != 138.5:
            continue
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
def _spearman_joint_intervals(sp_pairs):
    """For each Spearman pair, return tight [lo, hi] intervals where BOTH 3-dp rho and
    two-tailed 3-dp p round to the SPSS targets (shrunk by 2e-6 for float safety)."""
    lo_b, hi_b = [], []
    for a, b in sp_pairs:
        rt, pt = T.SPEARMAN[(a, b)]
        N = 21 if "QEndM" in (a, b) else 22
        grid = np.linspace(rt - 0.0006, rt + 0.0006, 12001)
        tval = grid * np.sqrt((N - 2) / (1 - grid ** 2))
        pval = 2 * t_dist.sf(np.abs(tval), N - 2)
        ok_r = np.array([f"{x:.3f}" == f"{rt:.3f}" for x in grid])
        if (a, b) == ("QDiffM", "QSocM"):
            ok_p = pval < 0.0005
        else:
            ok_p = np.array([f"{p:.3f}" == f"{pt:.3f}" for p in pval])
        both = grid[ok_r & ok_p]
        lo_b.append(float(both[0]) + 2e-6)
        hi_b.append(float(both[-1]) - 2e-6)
    return np.array(lo_b), np.array(hi_b)


def _norm_rank(x):
    """Centered unit-norm mid-ranks for a 1-D vector (identical to scipy/SPSS Spearman)."""
    gt = (x[:, None] > x[None, :]).sum(1)
    eq = (x[:, None] == x[None, :]).sum(1)
    r = gt + (eq + 1) * 0.5
    r -= r.mean()
    nrm = np.sqrt(np.dot(r, r))
    return r / nrm if nrm > 0 else r


def stage_3b(model, items_p, rng, n_iter, n_restarts=3):
    pa, pb = model.p_a, model.p_b
    c20 = model.c20
    r21 = model.rows21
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
    k = np.array([len(T.THEMES[n]) for n in THEME_NAMES], int)
    lo_b, hi_b = _spearman_joint_intervals(model.sp_pairs)

    # Conditional Gaussian copula regression setup (themes given fixed Obj/Pers delays)
    vn = T.SPEARMAN_VARS
    Sig = np.eye(7)
    for (va, vb), (rt, _) in T.SPEARMAN.items():
        ia, ib = vn.index(va), vn.index(vb)
        Sig[ia, ib] = Sig[ib, ia] = rt
    ro = (rankdata(model.obj) - 0.5) / 22.0
    zo = norm.ppf(ro)
    zo = (zo - zo.mean()) / zo.std()
    rp = (rankdata(model.pers) - 0.5) / 22.0
    zp = norm.ppf(rp)
    zp = (zp - zp.mean()) / zp.std()
    Z_op = np.column_stack([zo, zp])
    B_reg = np.linalg.solve(Sig[5:, 5:], Sig[:5, 5:].T)
    w_eig, V_eig = np.linalg.eigh(Sig[:5, :5] - Sig[:5, 5:] @ B_reg)
    L_cond = (V_eig * np.sqrt(np.maximum(w_eig, 1e-6))) @ V_eig.T
    P_basis, _ = np.linalg.qr(np.column_stack([np.ones(22), Z_op]))

    idx22_i = np.array([i for i, _ in model.sp22])
    idx22_a = np.array([a for _, (a, _) in model.sp22])
    idx22_b = np.array([b for _, (_, b) in model.sp22])
    idx21_i = np.array([i for i, _ in model.sp21])
    idx21_a = np.array([a for _, (a, _) in model.sp21])
    idx21_b = np.array([b for _, (_, b) in model.sp21])
    r22_obj = _norm_rank(model.obj)
    r22_pers = _norm_rank(model.pers)
    r21_obj = _norm_rank(model.obj[r21])
    r21_pers = _norm_rank(model.pers[r21])

    n_b1 = min(80_000, n_iter)
    n_b2 = min(80_000, n_iter)
    n_b3 = min(80_000, n_iter)

    def run_phase(Tc_init, Tfull, n_steps, T0, T1, w_ind, w_dq, w_q2, strict_dq, label):
        Tc = Tc_init.copy()
        Tfull[c20] = Tc
        TM = np.round(Tfull / model.cnt, 10)
        R22 = np.column_stack([_norm_rank(TM[:, j]) for j in range(4)] + [r22_obj, r22_pers])
        R21 = np.column_stack([_norm_rank(TM[r21, j]) for j in range(5)] + [r21_obj, r21_pers])
        row_sums = Tc.sum(1)

        def eval_state(R22_m, R21_m, rsums):
            rh = np.empty(20)
            rh[idx22_i] = (R22_m[:, idx22_a] * R22_m[:, idx22_b]).sum(0)
            rh[idx21_i] = (R21_m[:, idx21_a] * R21_m[:, idx21_b]).sum(0)
            ex = np.maximum(0.0, np.maximum(lo_b - rh, rh - hi_b))
            rnb = int((ex > 0).sum())
            dq = abs(int((rsums * rsums).sum()) - Q_all)
            nb = rnb + int(w_dq > 0 and dq > 0)
            smooth = float((ex * 100.0).sum() + ((ex * 200.0) ** 2).sum())
            val = float(w_ind * nb + (ex * 100.0).sum() + ((ex * w_q2) ** 2).sum() + w_dq * dq)
            return val, nb, rnb, dq, smooth

        cur_val, cur_nb, cur_rnb, cur_dq, cur_sm = eval_state(R22, R21, row_sums)
        best_key = (cur_dq if strict_dq else 0, cur_rnb, cur_sm)
        best_Tc, best_nb, best_dq = Tc.copy(), cur_nb, cur_dq
        t0 = time.time()
        log_every = 80_000

        for it in range(n_steps):
            if log_every and it % log_every == 0:
                print(f"  [{label}] it {it:>8}  nb={cur_nb:2d} (rho={cur_rnb:2d}, dQ={cur_dq:4d})  "
                      f"loss={cur_val:9.4f}  {time.time() - t0:5.1f}s", flush=True)
            Temp = T0 * (T1 / T0) ** (it / n_steps)
            j = int(rng.integers(5))
            col = Tc[:, j]
            lo, hi = int(k[j]), int(9 * k[j])
            u = rng.random()
            if u < 0.45:                                    # rank-neighbour swap (fine rho step)
                p = int(rng.integers(20))
                higher = col[col > col[p]]
                lower = col[col < col[p]]
                if rng.random() < 0.5 and len(higher):
                    nbv = higher.min()
                elif len(lower):
                    nbv = lower.max()
                else:
                    continue
                qs = np.where(col == nbv)[0]
                q = int(qs[int(rng.integers(len(qs)))])
                ch = ((p, col[q]), (q, col[p]))
            elif u < 0.65:                                  # random two-infant swap
                p, q = int(rng.integers(20)), int(rng.integers(20))
                if p == q or col[p] == col[q]:
                    continue
                ch = ((p, col[q]), (q, col[p]))
            elif u < 0.88:                                  # 4-infant move preserving S_j and Q_j
                p, q, r = int(rng.integers(20)), int(rng.integers(20)), int(rng.integers(20))
                if p == q or p == r or q == r:
                    continue
                need = int(col[q] + col[r] - col[p] - 2)
                if not (lo <= col[p] + 1 <= hi and lo <= col[q] - 1 <= hi
                        and lo <= col[r] - 1 <= hi and lo <= need + 1 <= hi):
                    continue
                cand = np.where(col == need)[0]
                cand = cand[(cand != p) & (cand != q) & (cand != r)]
                if not len(cand):
                    continue
                s = int(cand[int(rng.integers(len(cand)))])
                ch = ((p, col[p] + 1), (q, col[q] - 1), (r, col[r] - 1), (s, need + 1))
            else:                                           # 3-infant move preserving S_j and Q_j
                p, q = int(rng.integers(20)), int(rng.integers(20))
                if p == q:
                    continue
                need = int(2 * col[p] + 3 - col[q])
                if not (lo <= col[p] + 2 <= hi and lo <= col[q] - 1 <= hi and lo <= need - 1 <= hi):
                    continue
                cand = np.where(col == need)[0]
                cand = cand[(cand != p) & (cand != q)]
                if not len(cand):
                    continue
                r = int(cand[int(rng.integers(len(cand)))])
                ch = ((p, col[p] + 2), (q, col[q] - 1), (r, need - 1))

            old = [(i, int(col[i])) for i, _ in ch]
            for i, nv in ch:
                row_sums[i] += nv - col[i]
                col[i] = nv
            Tfull[c20, j] = col
            tm_j = np.round(Tfull[:, j] / model.cnt[:, j], 10)
            old22 = R22[:, j].copy() if j < 4 else None
            old21 = R21[:, j].copy()
            if j < 4:
                R22[:, j] = _norm_rank(tm_j)
            R21[:, j] = _norm_rank(tm_j[r21])

            nval, nnb, nrnb, ndq, nsm = eval_state(R22, R21, row_sums)
            if nval <= cur_val or rng.random() < np.exp((cur_val - nval) / Temp):
                cur_val, cur_nb, cur_rnb, cur_dq, cur_sm = nval, nnb, nrnb, ndq, nsm
                nkey = (ndq if strict_dq else 0, nrnb, nsm)
                if nkey < best_key:
                    best_key = nkey
                    best_Tc, best_nb, best_dq = Tc.copy(), nnb, ndq
                    if ndq == 0 and nrnb == 0:
                        break
            else:
                for i, ov in old:
                    row_sums[i] += ov - col[i]
                    col[i] = ov
                Tfull[c20, j] = col
                if j < 4:
                    R22[:, j] = old22
                R21[:, j] = old21
        return best_Tc, best_nb, best_dq, best_key

    overall_best_key = (999999, 999, 1e12)
    overall_best_Tc = None
    overall_best_nb = 999

    for r_idx in range(n_restarts):
        E = rng.standard_normal((22, 5))
        E = E - P_basis @ (P_basis.T @ E)
        Ue, _, Vt = np.linalg.svd(E, full_matrices=False)
        Z_th = Z_op @ B_reg + (Ue @ Vt * np.sqrt(22.0)) @ L_cond

        Tc0 = np.zeros((20, 5), int)
        for j in range(5):
            lo, hi = int(k[j]), int(9 * k[j])
            z = Z_th[c20, j]
            z = (z - z.mean()) / z.std()
            sd_t = np.sqrt((Q[j] - S[j] ** 2 / 20.0) / 19.0)
            v = np.clip(np.rint(S[j] / 20.0 + sd_t * z), lo, hi).astype(int)
            while v.sum() != int(S[j]):
                i = int(rng.integers(20))
                step = 1 if v.sum() < S[j] else -1
                if lo <= v[i] + step <= hi:
                    v[i] += step

            def lossA(vec, j=j):
                d = abs(int((vec ** 2).sum()) - int(Q[j]))
                return d / 2.0, int(d > 0), ""

            def propA(vec, lo=lo, hi=hi):
                p, q = rng.integers(20, size=2)
                if p == q or vec[p] + 1 > hi or vec[q] - 1 < lo:
                    return None
                return [(p, vec[p] + 1), (q, vec[q] - 1)]

            v, bA = metropolis(v, propA, lossA, rng, 200_000, 2.0, 0.01,
                               f"3b multiset {THEME_NAMES[j]}", log_every=0)
            assert bA == 0, f"no exact multiset found for {THEME_NAMES[j]}"
            Tc0[np.argsort(z), j] = np.sort(v)

        Tfull = np.zeros((22, 5))
        for j, n in enumerate(THEME_NAMES):
            Tfull[pa, j], Tfull[pb, j] = model.partial_tot[n]

        Tc1, _, _, _ = run_phase(Tc0, Tfull, n_b1, 1.5, 0.005, 0.0, 0.003, 200.0, False,
                                 f"3b r{r_idx + 1}/B1")
        Tc2, _, _, _ = run_phase(Tc1, Tfull, n_b2, 0.6, 0.003, 0.05, 0.04, 200.0, True,
                                 f"3b r{r_idx + 1}/B2")
        Tc3, nb3, dq3, key3 = run_phase(Tc2, Tfull, n_b3, 0.35, 0.002, 0.12, 0.25, 200.0, True,
                                        f"3b r{r_idx + 1}/B3")
        print(f"  [3b restart {r_idx + 1}] nb={nb3} dQ={dq3} smooth={key3[2]:.4f}", flush=True)
        if key3 < overall_best_key:
            overall_best_key = key3
            overall_best_Tc = Tc3.copy()
            overall_best_nb = nb3
            if dq3 == 0 and key3[1] == 0:
                break

    return overall_best_Tc.astype(float), overall_best_nb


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
        return 5000.0 * lp + 0.05 * ls, nb, f"secondary={ls:9.2f} mean|dr|={mad:.4f}"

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

    return metropolis(X, propose, loss, rng, n_iter, 50.0, 0.05, "3d swaps", log_every=200_000,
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
    print("Step 3b: theme totals of the 20 complete infants")
    Tc, b1 = stage_3b(model, items_p, rng, N_3B)
    print(f"Step 3b finished with {b1} Spearman/Q_all constraint(s) outside window; proceeding to Step 3c.")
    print("Step 3c: items within themes")
    Xc, b2 = stage_3c(model, Tc, rng, N_3C)
    if b2 > 0:
        raise RuntimeError(f"Step 3c did not find exact item matrices (loss={b2}); increase SYN_3C")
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
