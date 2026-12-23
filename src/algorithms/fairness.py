"""Satisfaction and fairness. Satisfaction = score / 5, so every value is in [0, 1]."""
import pandas as pd


def satisfaction(matrix, max_score=5.0):
    return matrix / max_score


def group_satisfaction(matrix):
    return satisfaction(matrix).mean(axis=1)


def gap_fairness(sat):
    """1 - (happiest - least happy). 1 means everyone is equally satisfied."""
    return 1 - (sat.max(axis=1) - sat.min(axis=1))


def std_dev(sat):
    return sat.std(axis=1, ddof=0)


def jain_index(sat):
    """Between 1/n (very unfair) and 1 (perfectly fair)."""
    n = sat.shape[1]
    return (sat.sum(axis=1) ** 2) / (n * (sat ** 2).sum(axis=1))


def fairness_report(matrix):
    sat = satisfaction(matrix)
    return pd.DataFrame({
        "GroupSatisfaction": sat.mean(axis=1),
        "MinSatisfaction": sat.min(axis=1),
        "GapFairness": gap_fairness(sat),
        "StdDev": std_dev(sat),
        "JainIndex": jain_index(sat),
    })
