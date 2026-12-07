# Mixed-effects models for "Evaluating Gemma 4 Coding Agents with swegemma"
# Run from the repository root:  Rscript analysis/analysis.R
# Exact tests (Wilson intervals, McNemar, Cochran's Q, trend) are in stats_exact_tests.py.
# fastapi_14851 is excluded because it passes with an empty patch.

library(dplyr)
library(lme4)   # frequentist mixed model
library(brms)   # Bayesian mixed model (preferred: small data, likely singular glmer fits)

d <- read.csv("results/per_issue_runs.csv") |> filter(issue != "fastapi_14851")

# Same agent (v7) across model sizes: E2B = 0, E4B = 1, 31B = 2
v7 <- d |>
  filter(agent == "v7") |>
  mutate(size = c(E2B = 0, E4B = 1, `31B` = 2)[model])

# Frequentist fit; expect a singular-fit or convergence warning with this little data
m_res <- glmer(resolved ~ size + (1 | issue), family = binomial, data = v7)
summary(m_res)

# Bayesian fit with weakly informative priors
priors <- c(prior(normal(0, 2), class = "b"),
            prior(normal(0, 2), class = "Intercept"),
            prior(exponential(1), class = "sd"))

b_res <- brm(resolved ~ size + (1 | issue), family = bernoulli(), data = v7,
             prior = priors, chains = 4, iter = 4000, seed = 1)
summary(b_res)
hypothesis(b_res, "size > 0")

b_pat <- update(b_res, formula. = patched ~ size + (1 | issue), newdata = v7)
summary(b_pat)

# Sensitivity: insert the 12B v3 run between E4B and 31B (its agent differs slightly from v7)
sizes <- d |>
  filter(run %in% c("v7_E2B", "v7_E4B", "v3_12B", "v7_31B")) |>
  mutate(size = c(E2B = 0, E4B = 1, `12B` = 2, `31B` = 3)[model])

b_res4 <- update(b_res, newdata = sizes)
summary(b_res4)
