import numpy as np
import pytest

from regression import fit, validate_features, validate_targets


def quadratic_dataset(n_samples: int = 30, noise: float = 0.05) -> tuple:
    rng = np.random.default_rng(42)
    X = rng.uniform(-3, 3, size=(n_samples, 2))
    y = (
        3.0 * X[:, 0] ** 2
        - 2.0 * X[:, 1] ** 3
        + np.sin(X[:, 0]) * X[:, 1]
        + noise * rng.standard_normal(n_samples)
    )
    return X, y


def test_fit_rejects_invalid_features():
    X, y = quadratic_dataset(n_samples=30)
    with pytest.raises(ValueError):
        validate_features(X.ravel())
    with pytest.raises(ValueError):
        validate_features(np.full((5, 2), np.nan, dtype=float))


def test_fit_rejects_invalid_targets():
    X, y = quadratic_dataset(n_samples=30)
    with pytest.raises(ValueError):
        validate_targets(y.reshape(-1, 1))
    with pytest.raises(ValueError):
        validate_targets(np.append(y, np.nan))
    with pytest.raises(ValueError):
        validate_targets(y[:-1], n_samples=len(X))


def test_fit_rejects_nan_targets():
    X, y = quadratic_dataset(n_samples=30)
    with pytest.raises(ValueError):
        fit(X, np.append(y, np.nan))
