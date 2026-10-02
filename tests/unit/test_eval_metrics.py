"""eval.metrics on hand-computed confusion cases and tiny score cases (synthetic only)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from apt_ids.eval.metrics import (
    COMBO_PROBA_NOTE,
    METRIC_NAMES,
    ConfusionCounts,
    confusion_counts,
    evaluate,
    metrics_from_confusion,
    summarize,
    summarize_values,
)

# 10 rows: 4 attacks (1), 6 benign (0). Predictions: 3 attacks caught, 1 false alarm.
Y_TRUE = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
Y_PRED = [1, 1, 1, 0, 1, 0, 0, 0, 0, 0]


def test_confusion_counts_by_hand() -> None:
    c = confusion_counts(Y_TRUE, Y_PRED)
    assert (c.tp, c.tn, c.fp, c.fn) == (3, 5, 1, 1)
    assert c.n == 10 and c.n_positive == 4


def test_every_equation_by_hand() -> None:
    m = evaluate(Y_TRUE, Y_PRED)
    assert m.accuracy == pytest.approx(0.8)  # Eq. 1
    assert m.precision == pytest.approx(0.75)  # Eq. 2
    assert m.recall == pytest.approx(0.75)  # Eq. 3
    assert m.f1 == pytest.approx(0.75)  # Eq. 4
    assert m.specificity == pytest.approx(5 / 6)  # TNR
    assert m.fpr == pytest.approx(1 / 6)
    assert m.fnr == pytest.approx(0.25)
    assert m.specificity is not None and m.fpr is not None
    assert m.specificity + m.fpr == pytest.approx(1.0)  # TNR = 1 - FPR
    assert m.recall is not None and m.fnr is not None
    assert m.recall + m.fnr == pytest.approx(1.0)  # TPR = 1 - FNR


def test_paper_auc_is_hard_label_balanced_accuracy() -> None:
    m = evaluate(Y_TRUE, Y_PRED)
    assert m.recall is not None and m.specificity is not None
    assert m.paper_auc == pytest.approx((m.recall + m.specificity) / 2)
    # with no score supplied the score-based metrics are absent, not guessed
    assert m.roc_auc is None and m.pr_auc is None


def test_paper_auc_differs_from_score_based_roc_auc() -> None:
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    score = np.array([0.1, 0.2, 0.3, 0.6, 0.4, 0.7, 0.8, 0.9])
    pred = (score >= 0.5).astype(int)
    m = evaluate(y, pred, score)
    assert m.paper_auc == pytest.approx((0.75 + 0.75) / 2)
    assert m.roc_auc == pytest.approx(0.9375)
    assert m.paper_auc != pytest.approx(m.roc_auc)


def test_dev07_regression_f1_is_not_recall() -> None:
    """The paper's Table 10 LR row printed F1 = recall (99.66) for P = 93.84, R = 99.66."""
    tp, fn = 9966, 34
    fp = round(tp / 0.9384) - tp
    m = metrics_from_confusion(ConfusionCounts(tp, 5000, fp, fn))
    assert m.precision == pytest.approx(0.9384, abs=1e-4)
    assert m.recall == pytest.approx(0.9966, abs=1e-4)
    assert m.f1 == pytest.approx(0.9666, abs=5e-4)
    assert m.f1 != pytest.approx(m.recall, abs=1e-3)


def test_roc_and_pr_from_scores_on_a_tiny_case() -> None:
    y = [0, 0, 1, 1]
    score = [0.1, 0.4, 0.35, 0.8]
    m = evaluate(y, [0, 0, 0, 1], score)
    assert m.roc_auc == pytest.approx(0.75)
    assert m.pr_auc == pytest.approx(0.5 * 1.0 + 0.5 * (2 / 3))


def test_notes_are_carried_and_dict_is_json_ready() -> None:
    m = evaluate(Y_TRUE, Y_PRED, np.linspace(0, 1, 10), notes=(COMBO_PROBA_NOTE,))
    assert m.notes == (COMBO_PROBA_NOTE,)
    text = json.dumps(m.as_dict(), allow_nan=False)
    loaded = json.loads(text)
    assert set(METRIC_NAMES) <= set(loaded)
    assert loaded["confusion"] == {"tp": 3, "tn": 5, "fp": 1, "fn": 1}


def test_no_true_positive_with_errors_gives_f1_zero() -> None:
    m = evaluate([1, 1, 0, 0], [0, 0, 1, 0])
    assert m.f1 == 0.0
    assert m.precision == 0.0 and m.recall == 0.0


def test_all_benign_test_set_is_undefined_not_zero() -> None:
    m = evaluate([0, 0, 0], [0, 0, 0], [0.1, 0.2, 0.3])
    assert m.recall is None and m.fnr is None and m.paper_auc is None
    assert m.precision is None and m.f1 is None  # no positive, no predicted positive
    assert m.specificity == 1.0 and m.accuracy == 1.0
    assert m.roc_auc is None and m.pr_auc is None


def test_all_attack_test_set_documented_degenerate_values() -> None:
    m = evaluate([1, 1, 1], [1, 1, 1], [0.9, 0.8, 0.7])
    assert m.recall == 1.0 and m.precision == 1.0 and m.f1 == 1.0
    assert m.specificity is None and m.fpr is None and m.paper_auc is None
    assert m.roc_auc is None  # one class
    assert m.pr_auc == 1.0


@pytest.mark.parametrize(
    ("y_true", "y_pred", "score"),
    [
        ([], [], None),
        ([0, 1], [0], None),
        ([0, 2], [0, 1], None),
        ([0, 1], [0, 3], None),
        ([0, 1], [0, 1], [0.1]),
        ([0, 1], [0, 1], [0.1, float("nan")]),
    ],
)
def test_invalid_inputs_raise(
    y_true: list[int], y_pred: list[int], score: list[float] | None
) -> None:
    with pytest.raises(ValueError):
        evaluate(y_true, y_pred, score)


def test_summarize_values_mean_and_sample_std() -> None:
    s = summarize_values([1.0, 2.0, 3.0, None])
    assert s.mean == pytest.approx(2.0) and s.std == pytest.approx(1.0) and s.n == 3
    one = summarize_values([5.0])
    assert one.mean == 5.0 and one.std is None and one.n == 1
    none = summarize_values([None, None])
    assert none.mean is None and none.std is None and none.n == 0


def test_summarize_covers_every_metric() -> None:
    rows = [evaluate(Y_TRUE, Y_PRED), evaluate([1, 0, 1, 0], [1, 0, 1, 0])]
    out = summarize(rows)
    assert set(out) == set(METRIC_NAMES)
    assert out["accuracy"].mean == pytest.approx((0.8 + 1.0) / 2)
    assert out["roc_auc"].n == 0  # no scores were supplied
