# Anisakis survey planner

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24699848.svg)](https://doi.org/10.5281/zenodo.24699848)

The market survey of Kochanowski et al. (2020), in which 259 seafood products were tested for *Anisakis simplex*
proteins with a chemiluminescent sandwich ELISA, shown unit by unit, with tools to plan a survey of your own and to
compare its results with the 2020 survey.

**Online, no installation: <https://maciejkochanowski.github.io/anisakis-survey/>**

The page runs in the browser. Data entered there stay on the computer.

| Part | What it does |
| --- | --- |
| 2020 survey | Every tested product as one dot, filled when the proteins were detected, grouped by product, processing or fish. Shares with exact 95% intervals, and larvae per kg for products in which larvae stay whole. All values as a table and as CSV. |
| Plan a survey | The number of units (and plates of the protocol) needed to find a contaminated product, to measure its share of positive units with a set precision, or to show a difference from a 2020 result with a set power. |
| Your results | Paste name, units tested and units positive per product. Exact intervals, the difference from a chosen 2020 result with Fisher's exact test and Holm's adjustment, larvae per kg, a check whether the positives could be false positives alone, and a printable report. |
| Method | Every formula and assumption of the page. |

| File | What it is |
| --- | --- |
| [`index.html`](index.html) | The page. One file; statistics, data and layout are inside it. |
| [`data/market_survey_2020.csv`](data/market_survey_2020.csv) | Table 3 of the paper: product, fishing area and processing place as printed on the packaging, units tested and positive. The columns `fish`, `processing` and `form` were assigned for this page from the product names. |
| [`checks/`](checks/) | Independent checks of every number the page computes (below). |

## Larvae per kg

The paper reports the share of positive products. The page also reads that share as a larval density, by the most
probable number principle used for counts from presence and absence in portions: with x positive of n portions of
m kg, D = −ln(1 − x/n) / m. This rests on the paper's finding that one larva in 200 g of canned fish was detected
after autoclaving (18 of 18 cans), and assumes that larvae are spread at random, still whole, and the only source of
signal. Clustering of parasites makes the value an underestimate; protein left in the flesh after larvae were removed
and cross-reacting anisakids make it a density of larva equivalents. The page gives no density for pastes, minced
products and surimi.

## Checks

- `checks/reference.py` computes reference values with scipy and statsmodels: exact, Wilson and Newcombe intervals,
  Fisher's exact test, the exact binomial test, Holm's adjustment, larvae per kg, and the three sample-size
  calculations (by direct search or by enumerating every possible outcome).
- `checks/check_core.mjs` runs the statistics of `index.html` itself on the same inputs. In version 1.0.0 all 15
  statistical checks (325 values) agree, with a largest difference of 4.7 × 10⁻¹² and every sample size identical. It
  also checks that the data inside the page equal the CSV file and the totals of Table 3 (29 products, 259 units,
  72 positive). Results: [`checks/results.md`](checks/results.md).
- `checks/check_page.py` opens the page in a headless browser and compares 13 shown values (every product row, the
  planner results and the comparison table) with values computed in Python.

```
pip install scipy statsmodels playwright
python -m playwright install chromium
python checks/reference.py
node checks/check_core.mjs
python checks/check_page.py
```

## Related

- Protocol and bench calculators for the assay: [anisakis-cl-elisa](https://github.com/maciejkochanowski/anisakis-cl-elisa),
  [doi:10.5281/zenodo.24669285](https://doi.org/10.5281/zenodo.24669285).
- Plate evaluation with a set false-positive rate: [lumicall](https://github.com/maciejkochanowski/lumicall),
  [doi:10.5281/zenodo.24666552](https://doi.org/10.5281/zenodo.24666552).

## Citation

Kochanowski M, Różycki M, Dąbrowska J, Karamon J, Sroka J, Antolak E, Bełcik A, Cencek T (2020) Development and
application of novel chemiluminescence immunoassays for highly sensitive detection of *Anisakis simplex* proteins in
thermally processed seafood. *Pathogens* 9(10): 777. [doi:10.3390/pathogens9100777](https://doi.org/10.3390/pathogens9100777)

Kochanowski M. Anisakis survey planner: the 2020 market survey of *Anisakis simplex* proteins in seafood, unit by unit,
with survey planning. Version 1.0.0. Zenodo. [doi:10.5281/zenodo.24699849](https://doi.org/10.5281/zenodo.24699849)
(all versions: [doi:10.5281/zenodo.24699848](https://doi.org/10.5281/zenodo.24699848)).

## Licence

Code (`index.html`, `checks/`): MIT. Data (`data/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
See [LICENSE](LICENSE).

Maciej Kochanowski, Department of Bacteriology and Bacterial Animal Diseases, National Veterinary Research Institute,
57 Partyzantów Avenue, 24-100 Puławy, Poland; ORCID [0000-0002-9982-3028](https://orcid.org/0000-0002-9982-3028);
maciej.kochanowski@piwet.pulawy.pl
