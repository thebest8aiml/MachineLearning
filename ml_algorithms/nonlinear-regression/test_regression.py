import numpy as np
import pytest

from regression import (
    cross_validate_model,
    evaluate,
    fit,
    load_dataset,
    load_model,
    predict,
    save_model,
    tune_model,
)


def quadratic_dataset(n_samples: int = 120, noise: float = 0.05) -> tuple:
    rng = np.random.default_rng(42)
    X = rng.uniform(-3, 3, size=(n_samples, 2))
    y = (
        3.0 * X[:, 0] ** 2
        - 2.0 * X[:, 1] ** 3
        + np.sin(X[:, 0]) * X[:, 1]
        + noise * rng.standard_normal(n_samples)
    )
    return X, y


def test_fit_predict_returns_correct_shape():
    X, y = quadratic_dataset(n_samples=60)
    model = fit(X, y)
    y_pred = predict(model, X)
    assert y_pred.shape == (60,)


def test_evaluate_returns_expected_metrics():
    X, y = quadratic_dataset(n_samples=80)
    model = fit(X, y)
    metrics = evaluate(model, X, y)
    assert set(metrics) == {"mse", "rmse", "r2"}
    assert metrics["rmse"] <= np.sqrt(metrics["mse"])


def test_nonlinear_fit_beats_linear_baseline():
    from sklearn.linear_model import LinearRegression

    X, y = quadratic_dataset(n_samples=200)
    model = fit(X, y)
    nn_r2 = evaluate(model, X, y)["r2"]

    linear_model = LinearRegression().fit(X, y)
    linear_r2 = evaluate(linear_model, X, y)["r2"]

    assert nn_r2 > linear_r2


def test_cross_validate_model_returns_fold_scores():
    X, y = quadratic_dataset(n_samples=90)
    model = fit(X, y)
    metrics = cross_validate_model(model, X, y, cv=3)

    scores = metrics["test_scores"]
    assert len(scores) == 3
    assert all(np.isfinite(scores))
    assert metrics["mean_test_score"] == pytest.approx(np.mean(scores))
    assert metrics["mean_test_score"] >= max(scores)
    assert metrics["std_test_score"] >= 0.0


def test_tune_model_returns_best_estimator():
    X, y = quadratic_dataset(n_samples=120)
    grid = tune_model(
        X,
        y,
        param_grid={
            "mlp__hidden_layer_sizes": [(32,), (64,)],
            "mlp__max_iter": [100, 200],
        },
        cv=3,
    )

    assert hasattr(grid, "best_estimator_")
    assert grid.best_estimator_ is not None
    assert "mlp__hidden_layer_sizes" in grid.best_params_
    assert "mlp__max_iter" in grid.best_params_


def test_save_and_load_model_round_trip(tmp_path):
    X, y = quadratic_dataset(n_samples=50)
    model = fit(X, y)

    path = save_model(model, str(tmp_path / "model.joblib"))
    loaded_model = load_model(path)

    np.testing.assert_allclose(predict(loaded_model, X), predict(model, X))


def test_load_dataset_reads_csv(tmp_path):
    n = 4
    rows = [f"{i}.5,{(i + 1) * 1.5},{(i + 2) ** 2}" for i in range(n)]
    path = tmp_path / "data.csv"
    path.write_text("f1,f2,y\n" + "\n".join(rows) + "\n")

    X, y = load_dataset(str(path), target_column=2)

    assert X.shape == (n, 2)
    assert y.shape == (n,)
