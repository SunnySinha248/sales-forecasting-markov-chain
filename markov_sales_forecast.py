"""Sales pipeline forecasting with an absorbing Markov chain.

Public portfolio adaptation of an MBA Data Mining for Business group project,
inspired by the IIM Bangalore case "Using Markov Chain to Forecast Sales
Booking" (IMB 757). The public workbook contains independently simulated data,
not the original case material.

Run: python markov_sales_forecast.py
Optional: python markov_sales_forecast.py --data /path/to/sample_data.xlsx

The model estimates eventual bookings from an existing pipeline, not a
quarter-specific forecast or a measured improvement in forecast accuracy.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, chi2_contingency


STATES = ["Lost", "Stage A", "Stage B", "Stage C", "Won"]
ACTIVE = ["Stage A", "Stage B", "Stage C"]
TERMINAL = ["Lost", "Won"]
PERIODS = ["Oct-Nov 2025", "Nov-Dec 2025", "Dec 2025-Jan 2026"]
# Allowed transitions in the synthetic sequential funnel.
ALLOWED = {
    "Stage A": ["Lost", "Stage A", "Stage B"],
    "Stage B": ["Lost", "Stage B", "Stage C"],
    "Stage C": ["Lost", "Stage C", "Won"],
}


def load_transition_data(excel_path, sheet_name="Transition Matrix"):
    """Load and validate the three 5 x 5 monthly tables in the workbook."""
    raw = pd.read_excel(excel_path, sheet_name=sheet_name, header=None)
    matrices = {}
    for period, start in zip(PERIODS, (2, 12, 22)):
        if raw.iloc[start - 1, 1:6].tolist() != STATES:
            raise ValueError(f"Unexpected column labels in {period}, {sheet_name}")
        if raw.iloc[start:start + 5, 0].tolist() != STATES:
            raise ValueError(f"Unexpected row labels in {period}, {sheet_name}")
        block = raw.iloc[start:start + 5, 1:6].apply(pd.to_numeric, errors="raise")
        data = block.to_numpy(dtype=float)
        if data.shape != (5, 5) or not np.isfinite(data).all() or (data < 0).any():
            raise ValueError(f"Invalid transition data: {period}, {sheet_name}")
        if sheet_name == "Transition Counts" and not np.all(data == np.floor(data)):
            raise ValueError("Opportunity counts must be integers.")
        matrix = pd.DataFrame(data, index=STATES, columns=STATES)
        for terminal in TERMINAL:
            if matrix.loc[terminal].drop(terminal).sum() != 0:
                raise ValueError(f"{terminal} must be an absorbing state.")
        for stage, allowed in ALLOWED.items():
            if matrix.loc[stage].drop(allowed).sum() != 0:
                raise ValueError(f"Unexpected transition from {stage}.")
        matrices[period] = matrix
    # Closed cohort: the ending distribution must match the next opening one.
    frames = list(matrices.values())
    for period, first, second in zip(PERIODS, frames, frames[1:]):
        if not np.allclose(first.sum(axis=0), second.sum(axis=1), rtol=0, atol=1e-6):
            raise ValueError(f"Monthly balances do not reconcile after {period}.")
    return matrices


def row_normalize(matrix):
    """Convert each row's transition amounts to probabilities."""
    totals = matrix.sum(axis=1)
    if (totals <= 0).any():
        raise ValueError("A transition row has no observations; cannot estimate it.")
    return matrix.div(totals, axis=0)


def compute_transition_matrices(monthly_data):
    """Return monthly matrices and the pooled transition probability matrix."""
    monthly_probs = {period: row_normalize(m) for period, m in monthly_data.items()}
    pooled = sum(monthly_data.values())
    return monthly_probs, pooled / len(monthly_data), row_normalize(pooled)


def anderson_goodman_test(first_period_counts):
    """Exploratory stage-dependence check using Pearson's chi-square.

    Use open-stage opportunity counts from the first period only, so this
    table does not repeatedly count the same opportunity. The allowed funnel
    transitions constrain destinations; rejecting independence does not prove
    first-order Markov behavior or predictive accuracy.
    """
    observed = first_period_counts.loc[ACTIVE]
    observed = observed.loc[:, observed.sum(axis=0) > 0]
    stat, p, dof, expected = chi2_contingency(observed, correction=False)
    return dict(statistic=stat, p_value=p, df=dof, min_expected=expected.min())


def likelihood_ratio_homogeneity_test(monthly_counts):
    """Compare monthly transition rates across active stages (G-test).

    Opportunity counts, not monetary amounts, determine the likelihood.
    Only allowed destinations enter each table. The test uses conditional
    transition likelihoods under a Markov model and an asymptotic chi-square
    reference distribution: it is an exploratory model-assumption check,
    not independent proof of future stability.
    """
    total_stat, total_df = 0.0, 0
    stage_results = {}
    for stage, destinations in ALLOWED.items():
        observations = np.array([
            matrix.loc[stage, destinations].to_numpy()
            for matrix in monthly_counts.values()
        ])
        # Drop destinations never observed; a zero-total period is not estimable.
        observations = observations[:, observations.sum(axis=0) > 0]
        if observations.shape[1] < 2 or (observations.sum(axis=1) == 0).any():
            raise ValueError(f"Insufficient transitions for homogeneity test: {stage}")
        stat, p, dof, expected = chi2_contingency(
            observations, correction=False, lambda_="log-likelihood"
        )
        stage_results[stage] = dict(
            statistic=stat, df=dof, p_value=p, min_expected=expected.min()
        )
        total_stat += stat
        total_df += dof
    return dict(
        statistic=total_stat, df=total_df,
        p_value=chi2.sf(total_stat, total_df), stage_results=stage_results
    )


def solve_absorbing_markov_chain(P):
    """Calculate N=(I-Q)^-1, expected resolution time, and B=N@R."""
    if list(P.index) != STATES or list(P.columns) != STATES:
        raise ValueError("Invalid state order or labels.")
    if not np.allclose(P.sum(axis=1), 1.0) or (P.to_numpy() < 0).any():
        raise ValueError("P must be a valid row-stochastic transition matrix.")
    Q = P.loc[ACTIVE, ACTIVE]
    R = P.loc[ACTIVE, TERMINAL]
    if max(abs(np.linalg.eigvals(Q.to_numpy()))) >= 1.0:
        raise ValueError("Eventual absorption is not guaranteed.")
    N = pd.DataFrame(
        np.linalg.solve(np.eye(len(ACTIVE)) - Q.to_numpy(), np.eye(len(ACTIVE))),
        index=ACTIVE, columns=ACTIVE,
    )
    B = N @ R
    expected_time = N.sum(axis=1).rename("Expected months to resolution")
    if not np.allclose(B.sum(axis=1), 1.0):
        raise ValueError("Absorption probabilities must sum to one.")
    return {"Q": Q, "R": R, "N": N, "B": B, "expected_time": expected_time}


def forecast_sales(monthly_values, model):
    """Apply value-weighted win probabilities to the final open pipeline."""
    ending_pipeline = list(monthly_values.values())[-1].sum(axis=0).loc[ACTIVE]
    win = model["B"]["Won"]
    result = pd.DataFrame({
        "Pipeline (USD M)": ending_pipeline,
        "Eventual win share (%)": win * 100,
        "Expected bookings (USD M)": ending_pipeline * win,
        "Expected months to resolution": model["expected_time"],
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "sample_data.xlsx")
    args = parser.parse_args()
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 10)

    monthly_values = load_transition_data(args.data, "Transition Matrix")
    monthly_counts = load_transition_data(args.data, "Transition Counts")
    # The two source sheets must describe the same observed transitions.
    for period in PERIODS:
        if not np.array_equal(monthly_values[period].to_numpy() > 0,
                              monthly_counts[period].to_numpy() > 0):
            raise ValueError(f"Mismatched value/count transition support in {period}")

    print("SALES PIPELINE FORECAST - SYNTHETIC DATA")
    print("1. Monthly transition value matrices (USD millions)")
    for period, matrix in monthly_values.items():
        print(f"\n{period}\n{matrix.round(2)}")

    monthly_probs, avg_data, P = compute_transition_matrices(monthly_values)
    print("\n2. Monthly value-weighted transition probability matrices")
    for period, matrix in monthly_probs.items():
        print(f"\n{period}\n{matrix.round(4)}")
    print("\nPooled transition values (monthly mean, USD M):\n", avg_data.round(2))
    print("\nPooled value-weighted transition probabilities P:\n", P.round(4))

    print("\n3. Exploratory assumption checks (opportunity counts)")
    association = anderson_goodman_test(monthly_counts[PERIODS[0]])
    print(f"Stage association: chi-square={association['statistic']:.4f}, "
          f"df={association['df']}, p={association['p_value']:.4g}")
    print("Reject independence at 5%." if association["p_value"] < .05
          else "Insufficient evidence to reject independence at 5%.")
    print("Funnel structure constrains transitions; this is not proof of the Markov property.")
    lrt = likelihood_ratio_homogeneity_test(monthly_counts)
    print(f"Monthly homogeneity: G^2={lrt['statistic']:.4f}, "
          f"df={lrt['df']}, p={lrt['p_value']:.4g}")
    print("Evidence of changing rates at 5%; pooled model requires caution."
          if lrt["p_value"] < .05 else
          "No statistically significant evidence of changing rates at 5%; not proof of stability.")
    if min([association["min_expected"]] +
           [x["min_expected"] for x in lrt["stage_results"].values()]) < 5:
        print("Caution: some expected cell counts are below five.")

    print("\n4. Absorbing Markov-chain results (value weighted)")
    model = solve_absorbing_markov_chain(P)
    for key in ("Q", "R", "N", "B"):
        print(f"\nMatrix {key}:\n{model[key].round(4)}")
    print("\nExpected months to Won OR Lost:\n", model["expected_time"].round(2))

    print("\n5. Eventual expected bookings from the ending open pipeline")
    forecast = forecast_sales(monthly_values, model)
    print(forecast.round(2).to_string())
    print(f"\nTotal open pipeline: USD {forecast['Pipeline (USD M)'].sum():,.2f}M")
    print(f"Expected eventual bookings: USD {forecast['Expected bookings (USD M)'].sum():,.2f}M")
    print("Results assume fixed deal values and stable future rates; no new deals are added.")
    print("Value-weighted rates and resolution times are not individual deal-count probabilities.")
    print("These are synthetic demonstration outputs, not verified real-world business outcomes.")


if __name__ == "__main__":
    main()
