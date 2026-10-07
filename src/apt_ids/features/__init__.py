"""Post-hoc feature-importance analysis (docs/ARCHITECTURE.md ``features/``; DEV-36).

``shap_importance`` explains a fitted tree model in its native output space; ``ranking`` holds the
numerical helpers (top-k, ranks, Spearman, overlap, subsampling, binning). The correlation filter
and the mutual-information selector are fitted steps and live in ``preprocess/features.py``
(session 19). Nothing here plots or reads files.
"""
