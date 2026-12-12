"""Train and evaluate the ScamShield TF-IDF + LogisticRegression/RandomForest model."""

from app.services.ml_classifier import SklearnScamClassifier


def main() -> None:
    classifier = SklearnScamClassifier()
    metrics = classifier.train_and_save()
    print("ScamShield ML Model trained successfully:")
    for key, value in metrics.items():
        print(f"  {key}: {value}")
    print(f"  artifact: {classifier.model_path}")


if __name__ == "__main__":
    main()
