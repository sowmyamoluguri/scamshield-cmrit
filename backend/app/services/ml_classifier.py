from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import joblib
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline

from app.config import settings
from app.services.training_data import LEGIT_SAMPLES, SCAM_SAMPLES


class BaseScamClassifier(ABC):
    """Abstract interface allowing seamless swap from scikit-learn to a transformer model."""

    model_name: str = "base"

    @abstractmethod
    def predict_scam_probability(self, text: str) -> float:
        """Return scam probability in [0.0, 1.0]."""


class SklearnScamClassifier(BaseScamClassifier):
    """TF-IDF + Voting Ensemble (LogisticRegression + RandomForest) classifier."""

    model_name = "tfidf-logreg-rf-ensemble-v1"

    def __init__(self, model_path: Optional[str] = None) -> None:
        self.model_path = Path(model_path or settings.model_artifact_path)
        self.pipeline: Optional[Pipeline] = None
        self._load_or_train()

    @staticmethod
    def build_pipeline() -> Pipeline:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=6000,
            sublinear_tf=True,
            strip_accents="unicode",
            lowercase=True,
        )
        logreg = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
        rf = RandomForestClassifier(
            n_estimators=150,
            max_depth=14,
            class_weight="balanced",
            random_state=42,
        )
        ensemble = VotingClassifier(
            estimators=[("lr", logreg), ("rf", rf)],
            voting="soft",
            weights=[0.65, 0.35],
        )
        return Pipeline([("tfidf", vectorizer), ("clf", ensemble)])

    def train_and_save(self) -> dict[str, float]:
        texts = SCAM_SAMPLES + LEGIT_SAMPLES
        labels = [1] * len(SCAM_SAMPLES) + [0] * len(LEGIT_SAMPLES)

        pipeline = self.build_pipeline()
        cv_scores = cross_val_score(pipeline, texts, labels, cv=5, scoring="f1")
        pipeline.fit(texts, labels)

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipeline, self.model_path)
        self.pipeline = pipeline

        return {
            "cv_f1_mean": round(float(cv_scores.mean()), 4),
            "cv_f1_std": round(float(cv_scores.std()), 4),
            "samples_total": len(texts),
        }

    def _load_or_train(self) -> None:
        if self.model_path.exists():
            try:
                self.pipeline = joblib.load(self.model_path)
                return
            except Exception:
                pass
        self.train_and_save()

    def predict_scam_probability(self, text: str) -> float:
        if not text or not text.strip():
            return 0.5
        if self.pipeline is None:
            self._load_or_train()
        proba = self.pipeline.predict_proba([text])[0][1]
        return float(max(0.0, min(1.0, proba)))


class TransformerScamClassifier(BaseScamClassifier):
    """
    Drop-in adapter for a fine-tuned HuggingFace transformer (e.g. DeBERTa / DistilBERT / IndicBERT).
    Wire up `transformers.pipeline('text-classification', model=...)` when GPU/model weights are deployed.
    """

    model_name = "transformer-adapter-stub"

    def __init__(self, model_id: str = "distilbert-base-uncased") -> None:
        self.model_id = model_id

    def predict_scam_probability(self, text: str) -> float:
        raise NotImplementedError(
            f"Transformer model '{self.model_id}' weights are not configured in this environment."
        )


_classifier_instance: Optional[BaseScamClassifier] = None


def get_scam_classifier() -> BaseScamClassifier:
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = SklearnScamClassifier()
    return _classifier_instance
