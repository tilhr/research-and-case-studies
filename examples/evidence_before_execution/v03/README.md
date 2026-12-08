# Evidence Before Execution — experiment 0.3

Synthetic fixtures only. No network, external services, production data or real credentials. Python 3.10+; standard library only.

From this directory:

```sh
python -m unittest -v
python boundary.py --out results
```

Expected: 15 tests; 1,458 case rows. Compare the regenerated summary rows (CSV line endings may differ) with [the recorded aggregate](results/summary.csv). Other generated result files are deliberately omitted from the repository; regenerate them with the command above. In revision 0.3, the authentication keys are public deterministic test fixtures and must not be used outside the experiment.

Interpretation and limitations: [Evidence Before Execution](../../../evidence-before-execution.md).
