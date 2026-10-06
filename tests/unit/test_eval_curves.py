"""Fixed-grid ROC / PR curves of eval.metrics (DEV-34 item 7): hand-computed and structural."""

from __future__ import annotations

import json

import numpy as np
import pytest

from apt_ids.eval.metrics import (
    CURVE_GRID_POINTS,
    CurveRecord,
    curve_grid,
    curve_grids,
    evaluate,
    pr_curve_grid,
    roc_curve_grid,
)

# the classic 4-row case: ROC vertices (0,0) (0,.5) (.5,.5) (.5,1) (1,1); AUC .75
Y = [0, 0, 1, 1]
S = [0.1, 0.4, 0.35, 0.8]


def test_grid_is_fixed_and_spans_zero_to_one() -> None:
    g = curve_grid()
    assert len(g) == CURVE_GRID_POINTS == 200
    assert g[0] == 0.0 and g[-1] == 1.0
    assert np.all(np.diff(g) > 0)
    with pytest.raises(ValueError):
        curve_grid(1)


def test_roc_grid_by_hand_on_five_point_grid() -> None:
    # grid 0, .25, .5, .75, 1 -> largest TPR with FPR <= g: .5 .5 1 1 1
    assert roc_curve_grid(Y, S, 5) == [0.5, 0.5, 1.0, 1.0, 1.0]


def test_pr_grid_by_hand_on_five_point_grid() -> None:
    # operating points (recall, precision): (0,1) (.5,1) (.5,.5) (1,2/3) (1,.5);
    # largest precision with recall >= g: g=0 -> 1, .25 -> 1, .5 -> 1, .75 -> 2/3, 1 -> 2/3
    got = pr_curve_grid(Y, S, 5)
    assert got is not None
    assert got == pytest.approx([1.0, 1.0, 1.0, 2 / 3, 2 / 3])


def test_curves_are_monotone_on_random_scores() -> None:
    rng = np.random.RandomState(3)
    y = rng.randint(0, 2, 500)
    s = np.round(rng.rand(500) * 0.5 + 0.4 * y, 2)  # ties on purpose
    roc, pr = roc_curve_grid(y, s), pr_curve_grid(y, s)
    assert roc is not None and pr is not None
    assert all(b >= a for a, b in zip(roc, roc[1:], strict=False))
    assert all(b <= a for a, b in zip(pr, pr[1:], strict=False))
    assert roc[-1] == 1.0 and 0.0 <= min(pr) and max(pr) <= 1.0


def test_perfect_and_worst_scores() -> None:
    y = [0, 0, 1, 1]
    assert roc_curve_grid(y, [0.0, 0.1, 0.8, 0.9], 4) == [1.0, 1.0, 1.0, 1.0]
    assert roc_curve_grid(y, [0.9, 0.8, 0.1, 0.0], 4) == [0.0, 0.0, 0.0, 1.0]


def test_stored_aucs_are_the_metric_scalars_of_the_same_scores() -> None:
    rng = np.random.RandomState(0)
    y = rng.randint(0, 2, 300)
    s = rng.rand(300)
    m = evaluate(y, (s >= 0.5).astype(int), s)
    rec = curve_grids(y, s, m)
    assert rec.roc_auc == m.roc_auc and rec.pr_auc == m.pr_auc
    assert rec.n_points == CURVE_GRID_POINTS and rec.roc_tpr is not None
    # the grid is a sampling of the same curve: its area is close to, not claimed equal to, the AUC
    area = float(np.trapezoid(rec.roc_tpr, curve_grid()))
    assert area == pytest.approx(m.roc_auc, abs=0.01)


def test_undefined_curves_are_none_like_the_scalars() -> None:
    assert roc_curve_grid([0, 0, 0], [0.1, 0.2, 0.3]) is None  # one class
    assert pr_curve_grid([0, 0, 0], [0.1, 0.2, 0.3]) is None  # no positive
    assert roc_curve_grid([1, 1], [0.1, 0.2]) is None
    assert pr_curve_grid([1, 1], [0.1, 0.2]) is not None
    m = evaluate([0, 0, 0], [0, 0, 0], [0.1, 0.2, 0.3])
    rec = curve_grids([0, 0, 0], [0.1, 0.2, 0.3], m)
    assert rec.roc_tpr is None and rec.pr_precision is None and rec.roc_auc is None


def test_bad_input_is_refused() -> None:
    with pytest.raises(ValueError):
        roc_curve_grid([0, 1], [0.1, float("nan")])
    with pytest.raises(ValueError):
        roc_curve_grid([0, 2], [0.1, 0.2])
    with pytest.raises(ValueError):
        pr_curve_grid([0, 1, 1], [0.1, 0.2])


def test_record_is_json_serialisable() -> None:
    m = evaluate(Y, [0, 0, 0, 1], S)
    rec = curve_grids(Y, S, m, 5)
    assert isinstance(rec, CurveRecord)
    json.dumps(rec.as_dict(), allow_nan=False)
