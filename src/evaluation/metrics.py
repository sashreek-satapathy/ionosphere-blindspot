import numpy as np


def valid_pairs(actual, predicted):
    """Return pairs where both actual and predicted values are finite."""
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    valid = np.isfinite(actual) & np.isfinite(predicted)

    return actual[valid], predicted[valid]


def mae(actual, predicted):
    """Calculate Mean Absolute Error."""
    actual, predicted = valid_pairs(actual, predicted)

    if len(actual) == 0:
        return np.nan

    return float(np.mean(np.abs(actual - predicted)))


def rmse(actual, predicted):
    """Calculate Root Mean Squared Error."""
    actual, predicted = valid_pairs(actual, predicted)

    if len(actual) == 0:
        return np.nan

    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def bias(actual, predicted):
    """Calculate mean prediction error."""
    actual, predicted = valid_pairs(actual, predicted)

    if len(actual) == 0:
        return np.nan

    return float(np.mean(predicted - actual))


def evaluate_reconstruction(actual, predicted):
    """Calculate a collection of reconstruction metrics."""
    return {
        "mae": mae(actual, predicted),
        "rmse": rmse(actual, predicted),
        "bias": bias(actual, predicted),
    }
