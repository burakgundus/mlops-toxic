from pathlib import Path

import joblib
import pandas as pd
from mlflow.pyfunc.model import PythonModel


DECISION_THRESHOLD = 0.5


class ToxicClassifier(PythonModel):
    """Six independent logistic regressions sharing one TF-IDF vectorizer."""

    def load_context(self, context) -> None:  # type: ignore[no-untyped-def]
        # MLflow 2.x can record Windows separators in paths later loaded on Linux.
        paths = {name: Path(context.artifacts[name]) for name in ("vectorizer", "models")}
        for name, path in paths.items():
            if not path.is_file():
                paths[name] = Path(str(path).replace("\\", "/"))
        self.vectorizer = joblib.load(paths["vectorizer"])
        self.models = joblib.load(paths["models"])

    def predict(self, context, model_input, params=None) -> pd.DataFrame:  # type: ignore[no-untyped-def]
        if isinstance(model_input, pd.DataFrame):
            texts = model_input["comment_text"]
        else:
            texts = model_input
        X = self.vectorizer.transform(texts)
        return pd.DataFrame(
            {label: model.predict_proba(X)[:, 1] for label, model in self.models.items()}
        )
