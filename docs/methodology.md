# Synthetic mortgage monitoring study

Every loan, observation date, outcome, coefficient and result in this study comes from an independently written simulation. Its inputs are invented design choices. The resulting numbers illustrate how to evaluate scoring implementations. They supply no evidence about a lender, borrower, mortgage market or investment.

## Portfolio and outcome

Each fictional mortgage has a single observation date. The outcome is a simulated binary indicator of a payment failure during the next twelve months. The generator draws the outcome directly from a twelve-month probability. It creates neither contractual payment histories nor event dates. The example has complete outcome observation and no servicing transfers, interventions or censoring.

| Cohort | Observation months | Loans | Function |
| --- | --- | ---: | --- |
| Development | January 2000–December 2001 | 9,600 | Estimate WoE weights, regression coefficients and trees. Freeze score bands for validation. |
| Validation | January–June 2003 | 3,600 | Assess the fixed models on a subsequent cohort. |
| Test | January–June 2005 | 4,800 | Assess a second subsequent cohort under a further simulated shift. |

The dates are scenario labels. Loan identifiers are unique across cohorts. The last development outcome window has matured before the first validation origin, and the last validation window has matured before the first test origin. No model specification is selected on either evaluation cohort. The execution checks include assertions for both loan separation and label maturity.

The pseudo-random generator is NumPy's default generator with seed 48713. Let the cohort index be $s=0,1,2$, in date order. Within each cohort, observation months are drawn uniformly. The generator initially draws four independent, integer-valued predictors.

| Variable | Interpretation | Invented distribution |
| --- | --- | --- |
| payment_burden | Mortgage payment as a percentage of monthly income | Uniform integers from 12 to 58 inclusive, plus $2s$ |
| equity_buffer | Equity as a percentage of property value | Uniform integers from −12 to 52 inclusive, less $3s$ |
| arrears_count | Number of earlier missed instalments in the scenario | Values 0, 1, 2, 3 with respective probabilities 0.68, 0.22, 0.08, 0.02 |
| reserve_months | Liquid reserves expressed in months of mortgage payment | Uniform integers from 0 to 16 inclusive |

For underlying unmasked predictor values $b,e,a,r$, the invented log-odds are

$$
-3.4 + 0.047(b-35) - 0.028(e-19) + 0.86a - 0.09(r-7)
 + 1.15\,\mathbf 1[b\ge49,\ e\le8] + 0.13s.
$$

A uniform random draw below the inverse-logit probability determines the event. The generator then masks each predictor independently with probability 0.025, 0.035, 0.012 and 0.055, respectively. The scenario therefore contains changes in the covariate mix, an interaction, and an unobserved change in baseline risk. The cohort index is excluded from both fitted models. Missing values simulate incomplete recorded information.

## WoE logistic scorecard

The analyst sets the cut points before fitting. They are 24, 34, 44 and 54 for payment burden; 0, 12, 25 and 38 for equity; 1, 2 and 3 for arrears, and 2, 5, 9 and 13 for reserves. A value equal to a cut belongs to the interval beginning there. The outer intervals are open-ended, and missing observations have their own bin.

For development bin $j$, add 0.5 to its event count and 0.5 to its non-event count. Divide each smoothed count by its own class total after smoothing all bins. Denote the resulting class shares by $p_{1j}$ and $p_{0j}$. The weight is $w_j=\log(p_{1j}/p_{0j})$. Each bin contributes $(p_{1j}-p_{0j})w_j$ to information value. All four prespecified predictors enter the regression. The model estimates an intercept and four coefficients using L2 regularisation with $C=1$. It applies the logistic transformation to the resulting margin $m$.

The continuous score is $510+[32/\log(2)][-m-\log(12)]$. The reference score of 510 denotes good-to-event odds of 12 to 1. An increase of 32 points doubles those odds. The model grades probabilities A, B, C, D or E, using cutoffs of 0.045, 0.10, 0.22 and 0.40. Equality at each boundary selects the higher-risk grade. No score rounding enters the grade calculation.

## Boosted trees and attribution

The challenger uses the same four recorded predictors. XGBoost fits 24 histogram-based logistic trees with maximum depth 3, learning rate 0.18, minimum child weight 10 and leaf regularisation 2. The starting event probability is 0.12. Rows and columns are fully sampled, with one worker and a fixed seed. Each finite feature takes the yes branch for a value strictly below the fitted split. Missing inputs follow the tree's stored default direction. Summing leaf contributions and the starting margin, then applying the inverse logit, yields a probability. Grading uses the same probability cutoffs as the scorecard.

Native TreeSHAP contributions are calculated for every test record. The feature contributions and baseline sum to the raw model margin. The report gives mean absolute feature contributions in log-odds units and checks the maximum residual. Correlated or differently distributed predictors can change an attribution summary. A contribution is a property of this fitted synthetic model.

## Discrimination, calibration and stability

The metrics table covers every record in each cohort. ROC AUC includes half credit for probability ties. Gini is twice the AUC less one. KS is the largest difference between true- and false-positive fractions at an attainable threshold. The Brier score averages squared differences between forecasts and binary outcomes.

Each model's own development forecast decile cutoffs define its calibration and stability bands. Duplicate cutoffs are removed. Later cohorts retain the same cutoffs. Each occupied band has a mean forecast and event fraction. For stability, add 0.5 observations to each bin count before normalising each cohort's distribution. The population stability index is the sum of $(q_j-p_j)\log(q_j/p_j)$, where $p_j$ and $q_j$ are the smoothed development and evaluation shares. This statistic measures score-distribution movement. A shift in conditional event rates can occur even with a small PSI.

## Illustrative test results

The test cohort contains 672 simulated events among 4,800 invented loans. Both models underpredict the 14.0% simulated event rate after the additional risk shift.

| Test measure | WoE logistic | XGBoost |
| --- | ---: | ---: |
| Mean forecast | 10.95% | 10.88% |
| AUC | 0.7991 | 0.8020 |
| Gini | 0.5983 | 0.6041 |
| KS | 0.4658 | 0.4823 |
| Brier score | 0.09848 | 0.09567 |
| PSI relative to development | 0.07383 | 0.05975 |

The small AUC difference describes this one synthetic draw. Model ranking on real loans, the benefit of intervention, and regulatory suitability would each require external evidence. The validation tables, fitted parameters and reference predictions are provided so the example can be checked and rerun.
