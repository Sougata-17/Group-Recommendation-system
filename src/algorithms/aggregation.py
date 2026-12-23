"""Group aggregation methods. Input: score matrix (restaurants x users), scale 1-5."""
import pandas as pd


def average(matrix):
    return matrix.mean(axis=1)


def least_misery(matrix):
    return matrix.min(axis=1)


def most_pleasure(matrix):
    return matrix.max(axis=1)


def borda(matrix):
    """Each user ranks restaurants; best gets n-1 points. Returned scaled to 0-1."""
    n = len(matrix)
    points = matrix.rank(method="average") - 1
    return points.sum(axis=1) / (max(n - 1, 1) * matrix.shape[1])


AGGREGATORS = {
    "average": average,
    "least_misery": least_misery,
    "most_pleasure": most_pleasure,
    "borda": borda,
}


def aggregate_all(matrix):
    return pd.DataFrame({name: fn(matrix) for name, fn in AGGREGATORS.items()})
