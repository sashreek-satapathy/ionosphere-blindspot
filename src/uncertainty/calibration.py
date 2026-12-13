import numpy as np


def absolute_errors(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    valid = np.isfinite(actual) & np.isfinite(predicted)
    return np.abs(actual[valid] - predicted[valid])


def error_quantile(actual, predicted, quantile=0.95):
    if not 0 < quantile < 1:
        raise ValueError("quantile must be between 0 and 1")

    errors = absolute_errors(actual, predicted)

    if len(errors) == 0:
        return np.nan

    return float(np.quantile(errors, quantile))


def prediction_interval(predictions, uncertainty):
    predictions = np.asarray(predictions, dtype=float)

    lower = predictions - uncertainty
    upper = predictions + uncertainty

    return lower, upper
