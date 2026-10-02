"""Train/test index splitters (docs/ARCHITECTURE.md ``split/``); depends on ``util`` only."""

from apt_ids.split.splitters import SplitResult, honest_mode_folds, paper_mode_split

__all__ = ["SplitResult", "honest_mode_folds", "paper_mode_split"]
