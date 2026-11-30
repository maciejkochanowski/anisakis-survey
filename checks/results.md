# Checks of the statistics

Every function of the page was run on the inputs of `checks/reference.json` and compared with values computed
independently in Python (`checks/reference.py`: scipy and statsmodels). Largest absolute difference per check:

| Check | Compared values | Largest difference | Allowed | Result | Reference |
| --- | ---: | ---: | ---: | --- | --- |
| Survey data in the page equal data/market_survey_2020.csv | 29 | 0 | 0 | pass | file comparison |
| Totals: 29 products, 259 tested, 72 positive (Table 3 of the paper) | 3 | 0 | 0 | pass | Table 3 |
| Group totals by processing and by fish | 17 | 0 | 0 | pass | sum in Python |
| Exact (Clopper-Pearson) 95% interval | 72 | 6.3e-15 | 1.0e-9 | pass | scipy.stats.binomtest().proportion_ci(method='exact') |
| Exact interval at 90% | 6 | 2.1e-15 | 1.0e-9 | pass | scipy |
| Wilson score interval | 68 | 2.2e-16 | 1.0e-9 | pass | statsmodels proportion_confint(method='wilson') |
| Newcombe interval for a difference of two shares | 16 | 1.1e-16 | 1.0e-9 | pass | statsmodels confint_proportions_2indep(method='newcomb') |
| Fisher's exact test, two-sided | 54 | 8.3e-13 | 1.0e-9 | pass | scipy.stats.fisher_exact |
| Exact binomial test, two-sided | 7 | 5.8e-15 | 1.0e-9 | pass | scipy.stats.binomtest |
| Binomial upper tail P(X >= x) | 7 | 2.4e-14 | 1.0e-10 | pass | scipy.stats.binom.sf |
| Holm adjustment | 12 | 0 | 1.0e-12 | pass | statsmodels multipletests(method='holm') |
| Larvae per kg (most probable number) with limits | 33 | 1.1e-12 | 1.0e-7 | pass | scipy beta quantiles, log transform |
| Units needed to find at least one positive | 8 | 0 | 0 | pass | direct search in Python |
| Upper limit of the share when every unit is negative | 12 | 5.6e-17 | 1.0e-10 | pass | scipy.stats.beta.ppf |
| Expected half-width of the exact interval | 10 | 4.7e-12 | 1.0e-9 | pass | full sum over all outcomes, scipy |
| Units needed for a given precision | 6 | 0 | 0 | pass | search over every n to 800, scipy |
| Power against a fixed earlier result | 9 | 8.2e-13 | 1.0e-9 | pass | enumeration of every outcome, scipy.stats.fisher_exact |
| Units needed to show a difference from an earlier result | 5 | 0 | 0 | pass | enumeration for every n to 250, scipy |

18 of 18 checks passed.
