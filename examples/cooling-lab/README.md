# Cooling Lab: five-minute compute burst

**Evidence status: deterministic simulation.** This offline example compares three fan controllers under the same fictional heat load: fixed speed, single threshold, and deadband. The aim is to minimize the fan-energy proxy while meeting a temperature limit and a switch budget.

## Run it

[**Open Cooling Lab in your browser**](https://tilhr.github.io/research-and-case-studies/cooling-lab/). No download or sign-in required.

For offline use, download [index.html](index.html) using GitHub’s **Download raw file** control, then open the saved file in a browser. No build, backend, accounts, or external requests are required.

1. Run the parameter sweep at the default room temperature of **24 °C**. Expect **32 of 88** settings to meet both limits.
2. Change only room temperature to **28 °C**. Run the comparison again, then rerun the sweep. Expect **0 of 88** settings to meet both limits.
3. Scrub the traces or jump to a fan switch or threshold crossing. Export the run as JSON to retain the scenario, metrics, and one-second traces.

From the repository root, run `node examples/cooling-lab/check.cjs` to check the expected counts and basic model invariants without a browser.

## Scope

The model uses a single well-mixed chamber and a one-second integration step. Fan energy is a cubic proxy, not a measured equipment specification. Sensor noise, airflow distribution, and actuation delay are not modeled. The sweep ranks only the tested settings; these results are not production measurements or operating recommendations.
