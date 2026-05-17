"""TF-IDF cosine similarity between resume and JD.

Key implementation choices:
  - ngram_range=(1, 2): bigrams catch phrases like "machine learning",
    "data pipeline" that unigrams miss.
  - sublinear_tf=True: replaces raw tf with 1 + log(tf). This is the
    anti-keyword-stuffing knob. Without it, writing "Python" 20 times
    inflates the score dramatically; with it, the marginal value
    flattens out fast.
  - stop_words='english': drops "the", "and", "of"... which would otherwise
    dominate the bigram space.
  - min_df=1: with only two documents we can't filter by document frequency.

Returns the raw cosine similarity in [0, 1].
"""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class TfidfBreakdown:
    """Score is the calibrated value (used in aggregator). Raw cosine is
    exposed for transparency — a value <0.3 looks bad but is actually normal
    for two short documents even when they're highly aligned topically.
    """
    score: float       # calibrated, fed into the aggregator
    raw_cosine: float  # untransformed cosine similarity in [0, 1]
    top_shared_terms: list[str]


def _calibrate(cosine: float) -> float:
    """Apply sqrt calibration to map [0, 1] cosine to a more intuitive range.

    Why: TF-IDF cosine on short documents (1-2 page resume + JD) sits in
    [0.10, 0.35] even for tight matches. Linear weighting then drags the
    final ATS score down regardless of how well the candidate fits. sqrt
    is monotonic (preserves ordering), maps [0, 1] → [0, 1], and bends the
    curve upward in the low-cosine regime where most realistic pairs land.

    Used by many production IR systems (Lucene's BM25 length-norm,
    Elasticsearch's field-length normalization). The raw cosine is still
    exposed in the breakdown for transparency.
    """
    return cosine ** 0.5


def score_tfidf(resume_text: str, jd_text: str, top_k_terms: int = 15) -> TfidfBreakdown:
    if not resume_text.strip() or not jd_text.strip():
        return TfidfBreakdown(score=0.0, raw_cosine=0.0, top_shared_terms=[])

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english",
        sublinear_tf=True,
        min_df=1,
        lowercase=True,
    )
    matrix = vectorizer.fit_transform([resume_text, jd_text])
    sim = float(cosine_similarity(matrix[0], matrix[1])[0, 0])

    # Compute top shared terms (terms with high tf-idf in BOTH docs).
    vocab = vectorizer.get_feature_names_out()
    resume_vec = matrix[0].toarray()[0]
    jd_vec = matrix[1].toarray()[0]
    shared_scores = resume_vec * jd_vec  # elementwise; both nonzero => shared
    top_idx = shared_scores.argsort()[::-1][:top_k_terms]
    top_terms = [vocab[i] for i in top_idx if shared_scores[i] > 0]

    return TfidfBreakdown(
        score=round(_calibrate(sim), 4),
        raw_cosine=round(sim, 4),
        top_shared_terms=top_terms,
    )
