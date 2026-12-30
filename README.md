# Sales Pipeline Forecasting Using Absorbing Markov Chains

**MBA academic group project - Data Mining for Business**

A probability-based model that estimates eventual sales bookings from the value held in each stage of an enterprise sales pipeline. The analysis combines transition matrices, exploratory statistical tests and absorbing Markov chains to support sales prioritisation and resource planning.

> **Data disclosure:** This public portfolio version uses independently simulated opportunities. It contains no original restricted case dataset or actual company records. All numerical results below describe the synthetic demonstration.

## Executive summary

- **$341.47M** ending open sales pipeline
- **$187.35M** expected eventual bookings
- **54.87%** estimated eventual conversion of open pipeline value
- **1,200** simulated opportunities tracked across three monthly transitions

[View the executive presentation (PDF)](./project_presentation.pdf) | [Explore the executed Jupyter notebook](./markov_sales_forecast_simple.ipynb)

## Business problem and objective

Treating the entire sales pipeline as guaranteed bookings ignores the possibility that deals will remain open, move to another stage, or be lost. A stage-based forecasting model provides a structured way to estimate how much existing opportunity value may ultimately be won and how long resolution may take.

The project addresses three business questions:

1. What share of the open pipeline is expected to become bookings?
2. How do eventual win shares and resolution times vary between stages?
3. How can these insights inform sales follow-up and capacity planning?

## Dataset

The synthetic cohort tracks 1,200 opportunities through three consecutive monthly transitions from October 2025 to January 2026. Deal values are fixed throughout the simulation, and no new opportunities enter the cohort.

| Workbook sheet | Description |
| --- | --- |
| Transition Matrix | Monetary transition values in USD millions |
| Transition Counts | Observed opportunity counts for statistical tests |
| Data Dictionary | Dataset origin, assumptions and field definitions |

The five states are **Stage A** (early stage), **Stage B** (intermediate stage), **Stage C** (mature stage), **Won** and **Lost**. The three open stages are transient states; Won and Lost are absorbing states.

[Download the synthetic dataset](./sample_data.xlsx)

## Analytical methodology

1. **Data preparation:** Load the monthly transition tables and check state labels, nonnegative values, absorbing states and month-to-month balance reconciliation.
2. **Transition probabilities:** Pool monetary transitions and divide each starting-state row by its total. The resulting transition matrix P is value-weighted.
3. **Exploratory hypothesis testing:** Examine stage dependence with Pearson's chi-square test (motivated by the Anderson-Goodman approach) and examine monthly transition homogeneity with a likelihood ratio test. Both use opportunity counts rather than dollar values.
4. **Absorbing Markov chain:** Partition P into Q (open-to-open transitions) and R (open-to-terminal transitions). Calculate the fundamental matrix N = (I - Q)⁻¹, the absorption matrix B = NR, and row sums of N for expected months to resolution.
5. **Sales forecast:** Multiply the ending open pipeline value in each stage by its eventual win share in B. Sum the stage-level estimates.

```mermaid
flowchart TD
    A["Monthly transition data"] --> B["Pooled value-weighted transition matrix"]
    A --> C["Count-based assumption checks"]
    B --> D["Absorbing Markov chain: Q, R, N and B"]
    C --> D
    D --> E["Eventual win and loss shares"]
    D --> F["Expected time to resolution"]
    E --> G["Expected sales bookings"]
    F --> H["Sales and resource planning"]
    G --> H
```

## Results

### Eventual bookings and resolution times

| Current stage | Open pipeline (USD M) | Eventual win share | Expected bookings (USD M) | Expected resolution (months) |
| --- | ---: | ---: | ---: | ---: |
| Stage A | 34.05 | 37.87% | 12.89 | 4.16 |
| Stage B | 129.67 | 50.96% | 66.08 | 3.16 |
| Stage C | 177.75 | 60.97% | 108.38 | 1.61 |
| **Total** | **341.47** | **54.87%** | **187.35** | -- |

Win shares and expected resolution times are value-weighted estimates. Resolution time includes both Won and Lost outcomes. The total win share is weighted by ending pipeline value.

### Statistical assumption checks

| Test | Statistic | df | p-value | Decision at 5% |
| --- | ---: | ---: | ---: | --- |
| Stage association (Pearson chi-square, first period open stages) | 999.65 | 8 | <0.001 | Reject independence |
| Monthly homogeneity (likelihood ratio) | 12.12 | 12 | 0.4364 | Fail to reject homogeneity |

The first result indicates association between starting and ending stages in the simulated funnel. Allowed transitions constrain possible destinations, so this does not establish the first-order Markov property. The second test finds insufficient evidence of monthly rate changes in the synthetic sample; it does not prove future stability.

## Business recommendations

- **Prioritise mature opportunities:** Stage C contributes $108.38M of expected bookings and has the shortest expected resolution time (1.61 months).
- **Improve early-stage qualification:** Stage A has the lowest eventual win share and longest expected resolution time. Review qualification criteria and stage handoffs.
- **Plan capacity using stage-level estimates:** Use the expected resolution periods as a directional planning input, not committed delivery dates.
- **Validate before deployment:** Backtest a defined-horizon forecast against held-out CRM bookings and compare forecast errors with a simple benchmark.

## Repository structure

| File | Purpose |
| --- | --- |
| [markov_sales_forecast.py](./markov_sales_forecast.py) | Reusable Python model and statistical tests |
| [markov_sales_forecast_simple.ipynb](./markov_sales_forecast_simple.ipynb) | Step-by-step executed notebook and results |
| [sample_data.xlsx](./sample_data.xlsx) | Synthetic data and data dictionary |
| [project_presentation.pdf](./project_presentation.pdf) | Executive summary, charts and recommendations |
| [requirements.txt](./requirements.txt) | Python packages used by the script |

## Run the project

The public version was tested with Python 3.12. Download or clone the repository and open a terminal in the project folder.

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python markov_sales_forecast.py
```

On Windows, activate the environment with ` .venv\Scripts\activate ` (Command Prompt) before installing the dependencies and running the script.

Expected final output:

```text
Total open pipeline: USD 341.47M
Expected eventual bookings: USD 187.35M
```

To use the notebook locally, install Jupyter in the same environment and open the notebook:

```bash
python -m pip install notebook
jupyter notebook markov_sales_forecast_simple.ipynb
```

Alternatively, open the notebook in Google Colab and upload the companion Python script and sample Excel file into the session. On GitHub, the saved notebook outputs can be read without executing the code.

## Technical stack

Python, pandas, NumPy, SciPy, openpyxl, Excel and Jupyter Notebook.

## Limitations

- All data is simulated, and the cohort contains no new opportunities.
- The forecast assumes fixed deal values and stable future transition rates.
- Estimated bookings are eventual bookings, not a forecast for a particular month or quarter.
- Expected resolution time includes losses as well as wins. It is not a win-only closing-time estimate.
- Statistical checks are exploratory. No claim of measured forecast accuracy or business impact is made.

## Academic attribution

This public portfolio adaptation relates to an MBA Data Mining for Business academic group project inspired by *Using Markov Chain to Forecast Sales Booking* (IMB 757, 2019), by Maneesh Bhandari, Pramod Kumar Bagri and U Dinesh Kumar, Indian Institute of Management Bangalore. The original case and accompanying restricted data are excluded. The synthetic dataset and public analysis illustrate the approach independently.
