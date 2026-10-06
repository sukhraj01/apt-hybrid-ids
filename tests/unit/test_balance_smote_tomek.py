"""SMOTETomek wrapper: reproducibility, report arithmetic, no mode parameter."""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pytest
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import TomekLinks

from apt_ids.balance.smote_tomek import smote_tomek


def _xy(n_major: int = 300, n_minor: int = 40, seed: int = 0) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(seed)
    major = rng.normal(0.0, 1.0, (n_major, 4))
    minor = rng.normal(1.0, 1.0, (n_minor, 4))  # overlapping, so Tomek links exist
    x = pd.DataFrame(np.vstack([major, minor]), columns=list("abcd"))
    y = pd.Series([0] * n_major + [1] * n_minor, name="label")
    return x, y


def test_equal_seed_reproduces_and_different_seed_changes() -> None:
    x, y = _xy()
    a, ya, _ = smote_tomek(x, y, 0)
    b, yb, _ = smote_tomek(x, y, 0)
    c, _, _ = smote_tomek(x, y, 1)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_series_equal(ya, yb)
    assert a.shape != c.shape or not a.equals(c)


def test_report_matches_separate_smote_and_tomek_runs() -> None:
    x, y = _xy()
    _, y_res, rep = smote_tomek(x, y, 3)
    xs, ys = SMOTE(random_state=3).fit_resample(x, y)
    # reference: SMOTE then TomekLinks("all") run explicitly
    ref_x, ref_y = TomekLinks(sampling_strategy="all").fit_resample(xs, ys)
    assert rep.n_before == {0: 300, 1: 40}
    assert rep.n_after_smote == {0: 300, 1: 300}
    assert rep.synthetic == 260
    assert rep.n_after == {0: int((y_res == 0).sum()), 1: int((y_res == 1).sum())}
    assert rep.n_after[0] == rep.n_after[1]  # equal classes (DEV-10 / Q2 premise)
    # links removed: derived value equals what an explicit SMOTE + TomekLinks run removed
    assert rep.tomek_links_removed == 300 - int((ref_y == 0).sum())
    assert rep.tomek_links_removed is not None and rep.tomek_links_removed > 0
    assert rep.n_total_after == 2 * 300 - 2 * rep.tomek_links_removed  # n = 2B - 2L


def test_output_shape_columns_and_name() -> None:
    x, y = _xy()
    x_res, y_res, _ = smote_tomek(x, y, 0)
    assert list(x_res.columns) == list(x.columns)
    assert y_res.name == "label"
    assert list(x_res.index) == list(range(len(x_res)))
    assert len(x_res) == len(y_res)


def test_rejects_single_class_and_length_mismatch() -> None:
    x, _ = _xy()
    with pytest.raises(ValueError, match="two classes"):
        smote_tomek(x, pd.Series([0] * len(x)), 0)
    with pytest.raises(ValueError, match="rows"):
        smote_tomek(x, pd.Series([0, 1]), 0)


def test_signature_has_no_mode_parameter() -> None:
    assert list(inspect.signature(smote_tomek).parameters) == ["x", "y", "seed"]


# ---------------------------------------------------------------- smote_tomek_marked (M6b, DEV-33)
def test_marked_output_equals_smote_tomek_and_marks_rows() -> None:
    from apt_ids.balance.smote_tomek import smote_tomek_marked

    x, y = _xy()
    x_res, y_res, rep = smote_tomek(x, y, 3)
    m = smote_tomek_marked(x, y, 3)
    pd.testing.assert_frame_equal(m.x, x_res)  # same rows, same order
    pd.testing.assert_series_equal(m.y, y_res)
    assert m.report == rep
    real = ~m.is_synthetic
    # real rows are exactly their input rows; synthetic rows are marked -1 and are new vectors
    assert np.array_equal(m.x.to_numpy()[real], x.to_numpy()[m.source_index[real]])
    assert np.all(m.source_index[m.is_synthetic] == -1)
    input_rows = {tuple(r) for r in x.to_numpy()}
    assert all(tuple(r) not in input_rows for r in m.x.to_numpy()[m.is_synthetic])
    # counts: created = kept + removed synthetic; input = kept real + removed real
    assert m.n_synthetic + m.synthetic_removed == rep.synthetic
    assert m.n_real + m.real_removed == len(x)
    assert m.n_real + m.n_synthetic == rep.n_total_after
    assert m.real_removed + m.synthetic_removed == 2 * (rep.tomek_links_removed or 0)
    assert m.real_removed > 0  # the overlapping fixture has Tomek links
    assert len(set(m.source_index[real].tolist())) == m.n_real  # no real row is used twice


def test_marked_rejects_one_class() -> None:
    from apt_ids.balance.smote_tomek import smote_tomek_marked

    x, _ = _xy()
    with pytest.raises(ValueError, match="two classes"):
        smote_tomek_marked(x, pd.Series([0] * len(x)), 0)
