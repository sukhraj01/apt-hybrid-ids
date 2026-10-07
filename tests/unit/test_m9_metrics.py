"""TPR at a given FPR, per-group recall, the validation threshold and the class-weighted models."""

from __future__ import annotations

import numpy as np
import pytest

from apt_ids.eval.metrics import per_group_recall, tpr_at_fpr
from apt_ids.eval.thresholds import select_threshold
from apt_ids.models.hybrid import make_weighted_base_models

# hand case: negatives score .1 .2 .3 .9, positives .4 .5 .8 .95
Y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
S = np.array([0.1, 0.2, 0.3, 0.9, 0.4, 0.5, 0.8, 0.95])


def test_tpr_at_fpr_hand_case() -> None:
    # descending scores: .95 P, .9 N, .8 P, .5 P, .4 P, .3 N, ...: FPR 0 -> TPR .25
    assert tpr_at_fpr(Y, S, 0.0) == pytest.approx(0.25)
    assert tpr_at_fpr(Y, S, 0.2) == pytest.approx(0.25)  # next vertex has FPR .25
    assert tpr_at_fpr(Y, S, 0.25) == pytest.approx(1.0)  # (.25, 1.0) is realised after .4
    assert tpr_at_fpr(Y, S, 1.0) == pytest.approx(1.0)


def test_tpr_at_fpr_ties_and_undefined() -> None:
    y = np.array([0, 1, 0, 1])
    s = np.array([0.5, 0.5, 0.1, 0.9])  # a tied negative / positive pair: no vertex between them
    assert tpr_at_fpr(y, s, 0.0) == pytest.approx(0.5)
    assert tpr_at_fpr(np.zeros(4, dtype=int), s, 0.1) is None
    with pytest.raises(ValueError, match="max_fpr"):
        tpr_at_fpr(y, s, 1.5)


def test_tpr_at_fpr_one_percent_on_a_large_hand_case() -> None:
    neg = np.linspace(0.0, 0.5, 1000, endpoint=False)  # scores 0 .. 0.4995
    pos = np.linspace(0.0, 1.0, 100)
    y = np.r_[np.zeros(1000, int), np.ones(100, int)]
    s = np.r_[neg, pos]
    # FPR <= 1% allows 10 negatives above the cut; positives above the 11th-largest negative
    cut = np.sort(neg)[::-1][10]
    assert tpr_at_fpr(y, s, 0.01) == pytest.approx(float((pos > cut).mean()))


def test_per_group_recall() -> None:
    groups = np.array(["Benign", "Benign", "DoS", "DoS", "DoS", "Bot", "Bot"])
    y = np.array([0, 0, 1, 1, 1, 1, 1])
    pred = np.array([1, 0, 1, 0, 1, 0, 0])
    out = {g.group: (g.n, g.detected, g.recall) for g in per_group_recall(groups, y, pred)}
    assert out == {"Bot": (2, 0, 0.0), "DoS": (3, 2, pytest.approx(2 / 3))}  # Benign ignored
    with pytest.raises(ValueError):
        per_group_recall(groups[:3], y, pred)


def test_select_threshold_hand_case() -> None:
    neg = np.arange(100) / 100.0  # .00 .. .99
    y = np.r_[np.zeros(100, int), np.ones(10, int)]
    s = np.r_[neg, np.full(10, 0.995)]
    sel = select_threshold(y, s, 0.01)  # k = 1: one negative may score >= the threshold
    assert sel.threshold == pytest.approx(np.nextafter(0.98, 1.0), abs=0, rel=0)
    assert sel.validation_fpr == pytest.approx(0.01) and sel.validation_recall == 1.0
    assert sel.n_negative == 100 and sel.n_positive == 10
    # the next lower float would let a second negative through
    lower = np.nextafter(sel.threshold, 0.0)
    assert int((neg >= lower).sum()) == 2


def test_select_threshold_uses_only_what_it_is_given_and_validates() -> None:
    y = np.array([0, 0, 0, 1])
    s = np.array([0.2, 0.4, 0.6, 0.9])
    assert select_threshold(y, s, 0.0).threshold == pytest.approx(np.nextafter(0.6, 1.0))
    with pytest.raises(ValueError, match="no negative"):
        select_threshold(np.ones(3, int), np.array([0.1, 0.2, 0.3]), 0.01)
    with pytest.raises(ValueError, match="NaN"):
        select_threshold(y, np.array([0.1, np.nan, 0.3, 0.4]), 0.01)
    assert select_threshold(y, s, 0.99).threshold == pytest.approx(np.nextafter(0.2, 1.0))


def test_weighted_base_models_carry_the_class_weights_and_nothing_else() -> None:
    rf, xgb = make_weighted_base_models(seed=5, n_negative=900, n_positive=100, n_jobs=2)
    assert rf.class_weight == "balanced_subsample" and rf.n_estimators == 100 and rf.max_depth == 4
    assert xgb.scale_pos_weight == pytest.approx(9.0)
    assert xgb.n_estimators == 100 and xgb.learning_rate == 1.0 and xgb.max_depth == 4
    assert rf.random_state == 5 and xgb.random_state == 5
    with pytest.raises(ValueError, match="both classes"):
        make_weighted_base_models(0, 10, 0)
