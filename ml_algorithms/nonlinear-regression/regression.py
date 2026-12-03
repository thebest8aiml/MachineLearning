import argparse
from typing import Optional, Tuple

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def load_dataset(filepath: str, target_column: int, has_header: bool = True) -> Tuple[np.ndarray, np.ndarray]:
    data = np.genfromtxt(
        filepath,
        delimiter=",",
        skip_header=1 if has_header else 0,
        missing_values="nan",
    )

    data = np.asarray(data, dtype=float)

    X = []
    y = []
    for row in data:
        X.append(list(row[:target_column]))
        y.append(float(row[target_column]))

    return np.asarray(X, dtype=float), np.asarray(y, dtype=float)


def validate_features(X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)

    if X.ndim != 2:
        raise ValueError(f"X must be 2D with shape (n_samples, n_features), got {X.shape}.")
    if np.isnan(X).any():
        raise ValueError("X must not contain NaN values.")

    return X


def validate_targets(y: np.ndarray, n_samples: Optional[int] = None) -> np.ndarray:
    y = np.asarray(y, dtype=float)

    if y.ndim != 1:
        raise ValueError(f"y must be 1D with shape (n_samples,), got {y.shape}.")
    if np.isnan(y).any():
        raise ValueError("y must not contain NaN values.")
    if n_samples is not None and len(y) != n_samples:
        raise ValueError(f"y has {len(y)} samples but expected {n_samples}.")

    return y


def create_model(hidden_layer_sizes: Tuple[int, ...] = (100, 50), max_iter: int = 500, random_state: int = 42) -> Pipeline:
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "mlp",
                MLPRegressor(
                    hidden_layer_sizes=hidden_layer_sizes,
                    activation="relu",
                    solver="adam",
                    max_iter=max_iter,
                    random_state=random_state,
                    early_stopping=True,
                ),
            ),
        ]
    )


def fit(X: np.ndarray, y: np.ndarray, model: Optional[Pipeline] = None, **mlp_kwargs) -> Pipeline:
    X = validate_features(X)
    validate_targets(y, n_samples=len(X))

    if model is None:
        model = create_model(**mlp_kwargs)

    model.fit(X, y)
    return model


def predict(model: Pipeline, X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    return np.asarray(model.predict(X), dtype=float).ravel()


def evaluate(model: Pipeline, X: np.ndarray, y: np.ndarray) -> dict:
    y_pred = predict(model, X)
    return {
        "mse": mean_squared_error(y, y_pred),
        "rmse": mean_squared_error(y, y_pred, squared=False),
        "r2": r2_score(y, y_pred),
    }


def cross_validate_model(model: Pipeline, X: np.ndarray, y: np.ndarray, cv: int = 3) -> dict:
    folds = KFold(n_splits=cv, shuffle=True, random_state=42)
    fold_scores = []

    for train_index, test_index in folds.split(X):
        X_train = X[train_index]
        y_train = y[train_index]
        X_test = X[test_index]
        y_test = y[test_index]

        fold_model = clone(model)
        fold_model.fit(X_train, y_train)
        fold_scores.append(evaluate(fold_model, X_test, y_test)["r2"])

    scores = np.asarray(fold_scores, dtype=float)

    return {
        "test_scores": [float(score) for score in scores],
        "mean_test_score": float(np.mean(scores)),
        "std_test_score": float(np.std(scores)),
    }


def tune_model(X: np.ndarray, y: np.ndarray, param_grid: dict, cv: int = 3, model: Optional[Pipeline] = None) -> GridSearchCV:
    if model is None:
        model = create_model()

    grid = GridSearchCV(estimator=model, param_grid=param_grid, cv=cv)
    grid.fit(X, y)
    return grid


def save_model(model: Pipeline, filepath: str) -> str:
    joblib.dump(model, filepath)
    return filepath


def load_model(filepath: str) -> Pipeline:
    return joblib.load(filepath)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nonlinear regression with scikit-learn.")
    parser.add_argument("dataset", help="Path to the CSV dataset.")
    parser.add_argument("--target-column", type=int, required=True, help="0-based index of the target column.")
    parser.add_argument("--test-size", type=float, default=0.2, help="Fraction of data to use for testing.")
    args = parser.parse_args()

    X, y = load_dataset(args.dataset, args.target_column, has_header=True)
    print(f"Loaded dataset with {X.shape[0]} samples and {X.shape[1]} features.")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=args.test_size, random_state=42)
    model = fit(X_train, y_train)
    predictions = predict(model, X_test)

    print(f"Trained nonlinear regression model on {X_train.shape[0]} samples.")
    print(f"Test set predictions shape: {predictions.shape}")

    metrics = evaluate(model, X_test, y_test)
    print(f"Mean squared error: {metrics['mse']:.4f}")
    print(f"Root mean squared error: {metrics['rmse']:.4f}")
    print(f"R^2 score: {metrics['r2']:.4f}")
