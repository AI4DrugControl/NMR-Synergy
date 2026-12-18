# NMR-Synergy

When does reranking generated structures with 1D NMR references outperform both generation and library search? NMR-Synergy locates that range of target coverage and computes the minimum spectral evidence that fixes each boundary as unseen scores vary within their bounds.

![Top-1 gain over the stronger baseline at fixed library size](results/synergy.png)

With five generated candidates, shading marks a gain over the stronger baseline. The CrossPub-NMR panel shows up to 1,000 targets. [Full curves](results/curves.csv) include the membership-only control.

| Collection | Queries | Winning target counts | Entry minimum | Exit minimum |
| --- | ---: | ---: | ---: | ---: |
| Measured samples | 294 | 124–249 | 183 | 909 |
| CrossPub-NMR | 2,991 | 95–792 | 97 | 20,013 |

One unit reveals one nucleus (¹H or ¹³C) for one reference across queries. For the measured exit, mandatory spectra and a minimum vertex cover give a lower bound of 891. Dynamic programming across formula groups establishes the minimum of 909.

## Reproduce

`python reproduce.py` runs with Python 3.10+ and the standard library. It recomputes all 300 [coverage settings](results/sensitivity.csv) from ranking counts and the four [primary minima](results/boundaries.csv) from grouped constraints. Other evidence costs are archived results. Unequal bounds denote unresolved minima.

[Core code](nmrsyn) accepts ranked candidates and paired scores as in the [synthetic test](tests/example.json). Raw spectra, individual study records and model weights are excluded. The optional figure script uses Matplotlib.
