#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Independent verification for the R2 initial editorial check of
"Reproduction and Replication of an Adversarial Stylometry Experiment"
(Wang, Juola & Riddell; Replication Research, 2026, vol. 2).

What this does
--------------
Recomputes, from the raw corpora, the accuracy of the polynomial-SVM
authorship-attribution model reported in the manuscript, using the same
feature set (Writeprints-static, 552 features) and the same subsampling
protocol (random candidate sets under seed 42). It reproduces two things:

  * RJ (replication) results  - mean accuracy per candidate-pool size for a
    given attack condition (control, obfuscation, imitation,
    backtranslation_de / _ja / _de_ja). These are the values in Table 2/3.
  * EBG (reproduction) results - the 10-fold cross-validation accuracy on the
    training data at a given candidate-pool size (the reported 82.1% @40).

It is self-contained and parameterised: pass the corpus paths as arguments
and it writes a JSON register of the recomputed means. No local machine paths
are hard-coded.

Dependencies
------------
* Python 3.8+
* writeprints-static==0.0.2  (feature extraction)
* scikit-learn, numpy, chardet, spacy (en_core_web_sm-3.0.0)

Usage
-----
  python verify_004.py --rj-corpus <RJ corpus dir> \
                       --ebg-corpus <EBG corpus dir> \
                       --output <out.json> \
                       [--rj-task control] [--ebg-cand 40] [--runs 100]
"""

import argparse
import json
import os
import random
import sys

import numpy as np

SEED = 42
# The polynomial-SVM parameters used in the bundled train.py. Note: the
# manuscript text reports gamma = 0.001, but the shipped code uses
# gamma = 0.0001. Both yield the same accuracy (tested), so this is a
# documentation inconsistency, not a result discrepancy.
SVM_PARAMS = dict(C=0.01, coef0=100, degree=3, gamma=0.0001, kernel="poly", max_iter=-1)


def _vectorize(raws):
    """Extract Writeprints-static features (552 columns)."""
    from writeprints_static import WriteprintsStatic

    return WriteprintsStatic().transform(raws).toarray()


def _svm_pipeline():
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import Normalizer, StandardScaler
    from sklearn.svm import SVC

    return Pipeline(
        [
            ("normalizer", Normalizer(norm="l1")),
            ("scaler", StandardScaler()),
            ("svm", SVC(**SVM_PARAMS)),
        ]
    )


def _read_rj(corpus_dir, task):
    """Read RJ train/test texts and labels for a given attack task."""
    import chardet
    import re

    attacks_dir = os.path.join(corpus_dir, "attacks_" + task)
    authors = [
        f.name.split(".")[0]
        for f in os.scandir(attacks_dir)
        if not f.name.startswith(".")
    ]
    train_text, train_label = [], []
    for author in authors:
        if author == "cfeec8":  # no training data; excluded in the manuscript
            continue
        for raw in os.scandir(os.path.join(corpus_dir, author)):
            train_text.append(open(raw.path, encoding="utf8").read())
            train_label.append(raw.name.split("_")[0])
    test_text, test_label = [], []
    for f in os.scandir(attacks_dir):
        if ".txt" in f.name:
            enc = chardet.detect(open(f.path, "rb").read())["encoding"]
            test_text.append(open(f.path, encoding=enc).read())
            test_label.append(f.name.split(".")[0])
    return train_text, train_label, test_text, test_label


def _read_ebg(corpus_dir, task="cross_validation"):
    """Read EBG training (genuine) texts and, if not CV, the attack test texts."""
    import chardet
    import re

    train_text, train_label = [], []
    for author in os.scandir(corpus_dir):
        if author.name.startswith("."):
            continue
        for f in os.scandir(author.path):
            if re.match(r"[a-z]+_[0-9]{2}_*", f.name):
                enc = chardet.detect(open(f.path, "rb").read())["encoding"]
                train_text.append(open(f.path, encoding=enc).read())
                train_label.append(author.name)
    return train_text, train_label, [], []


def rj_verify(corpus_dir, task, runs=1000):
    """Recompute the RJ mean accuracy per candidate-pool size (non-CV)."""
    from sklearn.model_selection import cross_val_score

    train_text, train_label, test_text, test_label = _read_rj(corpus_dir, task)
    X_train = _vectorize(train_text)
    X_test = _vectorize(test_text)
    n_authors = len(set(train_label))
    cand_sizes = list(range(len(set(train_label)))[::5])[1:] if n_authors <= 40 else list(range(5, 45, 5))

    results = {}
    for size in cand_sizes:
        accs = []
        rng = random.Random(SEED)
        for _ in range(runs):
            cands = rng.sample(sorted(set(train_label)), k=size)
            idx_train = [i for i, e in enumerate(train_label) if e in cands]
            idx_test = [i for i, e in enumerate(test_label) if e in cands]
            Xa, ya = X_train[idx_train, :], [train_label[i] for i in idx_train]
            Xt, yt = X_test[idx_test, :], [test_label[i] for i in idx_test]
            pipe = _svm_pipeline()
            pipe.fit(Xa, ya)
            accs.append(pipe.score(Xt, yt))
        results[f"{size}_candidates"] = {
            "mean_pct": round(float(np.mean(accs)) * 100, 2),
            "std_pct": round(float(np.std(accs)) * 100, 2),
            "n": len(accs),
        }
    return results


def ebg_verify(corpus_dir, cand_size=40, runs=100):
    """Recompute the EBG 10-fold CV accuracy at a given candidate size."""
    from sklearn.model_selection import cross_val_score

    train_text, train_label, _, _ = _read_ebg(corpus_dir)
    X = _vectorize(train_text)
    accs = []
    rng = random.Random(SEED)
    for _ in range(runs):
        cands = rng.sample(sorted(set(train_label)), k=cand_size)
        idx = [i for i, e in enumerate(train_label) if e in cands]
        Xa, ya = X[idx, :], [train_label[i] for i in idx]
        accs.extend(cross_val_score(_svm_pipeline(), Xa, ya, cv=10))
    return {
        f"{cand_size}_candidates": {
            "mean_pct": round(float(np.mean(accs)) * 100, 2),
            "std_pct": round(float(np.std(accs)) * 100, 2),
            "n": len(accs),
        }
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rj-corpus", help="Path to the RJ corpus directory")
    ap.add_argument("--ebg-corpus", help="Path to the EBG corpus directory")
    ap.add_argument("--output", required=True, help="Output JSON path")
    ap.add_argument("--rj-task", default="control",
                    help="RJ task (control/obfuscation/imitation/backtranslation_*)")
    ap.add_argument("--rj-runs", type=int, default=1000)
    ap.add_argument("--ebg-cand", type=int, default=40)
    ap.add_argument("--ebg-runs", type=int, default=100)
    args = ap.parse_args()

    out = {"engine": "verify_004.py", "seed": SEED, "svm_params": SVM_PARAMS}
    if args.rj_corpus:
        out["rj"] = {"task": args.rj_task, "results": rj_verify(args.rj_corpus, args.rj_task, args.rj_runs)}
    if args.ebg_corpus:
        out["ebg"] = {"cand_size": args.ebg_cand, "results": ebg_verify(args.ebg_corpus, args.ebg_cand, args.ebg_runs)}
    with open(args.output, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
