# KidneyLink: A Randomized Fixed-Parameter Algorithm for Kidney Exchange Optimization

## 1. Project Overview

KidneyLink is an algorithmic research project that investigates the application of parameterized algorithms and randomized color coding to the Kidney Exchange Problem.

Kidney exchange is a mechanism that allows incompatible donor-recipient pairs to exchange kidneys through compatible donation cycles or altruistic-donor-initiated donation chains.

The project implements a randomized Fixed-Parameter Tractable (FPT) algorithm based on the research of Maiti and Dey (2022), together with an exact solver used as a reference for experimental verification.

The implementation focuses on:

- Finding feasible kidney exchange cycles and altruistic donor paths.

- Maximizing the number of covered patients for small instances using an exact solver.

- Detecting whether at least a specified target number of patients can be covered using randomized color coding.

- Reconstructing actual exchange structures rather than returning only YES/NO decisions.

- Independently validating reconstructed solutions.

- Evaluating randomized reliability, computational performance, memory consumption, and scalability.

**Project type:** Academic research and algorithm implementation

**Course:** CMPS641 – Design and Analysis of Algorithms

**Programming language:** Python 3.10

**Primary algorithmic technique:** Randomized Color Coding and Fixed-Parameter Tractability

---

## 2. Problem Definition

The Kidney Exchange Problem can be represented using a directed compatibility graph:

\[

G=(V,A)

\]

where:

- \(V\) represents altruistic donors and incompatible donor-recipient pairs.

- \(A\) represents directed compatibility relationships.

- An edge \(u \\rightarrow v\) indicates that the donor associated with vertex \(u\) can donate to the recipient associated with vertex \(v\).

Two types of exchange structures are considered:

### 2.1 Exchange Cycles

A directed cycle represents a group of incompatible donor-recipient pairs exchanging kidneys.

Each vertex in the cycle must be distinct, and the final vertex must connect back to the first vertex.

### 2.2 Altruistic Donor Paths

An altruistic donor initiates a donation chain without receiving a kidney in return.

A valid path must:

- Start with an altruistic donor.

- Continue through compatible donor-recipient pairs.

- Respect the maximum permitted path length.

Altruistic donors are not counted as covered patients.

### 2.3 Optimization Objective

The objective is to select a collection of vertex-disjoint exchange cycles and altruistic donor paths that covers at least a specified target number of patients.

The selected structures must satisfy:

- Compatibility constraints.

- Maximum cycle length.

- Maximum path length.

- Vertex-disjointness.

- Valid altruistic donor starting conditions.

---

## 3. Research Foundation

The implementation is based on:

Maiti, A. and Dey, P. (2022).

**Parameterized Algorithms for Kidney Exchange.**

Proceedings of the International Joint Conference on Artificial Intelligence (IJCAI 2022), pages 405–411.

DOI: https://doi.org/10.24963/ijcai.2022/58

Official paper: https://www.ijcai.org/proceedings/2022/0058.pdf

### Selected Algorithm

Randomized Color-Coding-Based Fixed-Parameter Tractable Algorithm.

The main parameter is the target number of patients \(t\).

The algorithm uses random vertex color assignments to identify colorful exchange structures and combines them through dynamic programming.

According to the algorithm specification, the main theoretical properties include:

- Number of colors: \(3t\).

- Probability of a good coloring: at least \(e^{-3t}\).

- One-coloring running time: \(O^*(2^{O(t)})\).

- Repetition requirement for constant success probability: \(O(e^{3t})\) independent colorings.

The implementation also includes deterministic checks for sufficiently long altruistic paths and exchange cycles.

---

## 4. System Architecture

KidneyLink is organized into separate modules responsible for graph representation, exchange structure detection, dynamic programming, randomized solving, exact solving, and solution validation.

### Main Components

| Module | Responsibility |

|---|---|

| `graph.py` | Directed compatibility graph representation and validation |

| `color\_coding.py` | Random vertex color assignment |

| `colorful\_structures.py` | Detection of colorful cycles and altruistic paths |

| `dynamic\_programming.py` | Dynamic programming for colorful exchange combinations |

| `exact\_solver.py` | Exact kidney exchange optimization |

| `randomized\_solver.py` | Randomized FPT algorithm and solution reconstruction |

| `solution\_validation.py` | Independent validation of reconstructed solutions |

| `unified\_solver.py` | Unified interface for solver execution |

| `k\_path.py` | K-path algorithm |

| `long\_path.py` | Long-path detection |

| `long\_path\_fpt.py` | Fixed-parameter long-path algorithm |

| `long\_cycle\_fpt.py` | Fixed-parameter long-cycle algorithm |

### Algorithm Workflow

1\. Construct the directed compatibility graph.

2\. Validate graph and altruistic donor constraints.

3\. Assign random colors to graph vertices.

4\. Detect colorful exchange cycles and altruistic donor paths.

5\. Use dynamic programming to combine compatible colorful structures.

6\. Reconstruct the selected exchange structures.

7\. Independently validate the reconstructed solution.

8\. Return the decision, covered patient count, execution time, and solution details.

### Solution Reconstruction and Validation

An important implementation feature is that a positive randomized result is not accepted solely because the dynamic programming algorithm returns YES.

The implementation reconstructs the actual exchange structures and independently checks:

- Correct cycle and path structure.

- Valid directed compatibility edges.

- Maximum cycle and path lengths.

- Valid altruistic donor starting vertices.

- Vertex-disjointness.

- Minimum target coverage.

A randomized YES result is returned only when the reconstructed solution passes independent validation.

---

## 5. Installation and Requirements

### Prerequisites

- Python 3.10 or compatible version.

- Git.

- Windows, Linux, or macOS.

- pip.

### Clone the Repository

```bash

git clone YOUR\_GITHUB\_REPOSITORY\_URL

cd KidneyLink\_Project

```

Replace the repository URL with the actual GitHub repository address.

### Create a Virtual Environment

Windows PowerShell:

```powershell

python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

```

Linux/macOS:

```bash

python3 -m venv .venv

source .venv/bin/activate

```

### Install Dependencies

```bash

python -m pip install --upgrade pip

pip install -r requirements.txt

```

### Main Dependencies

| Library | Purpose |

|---|---|

| NetworkX | Directed graph representation and graph algorithms |

| NumPy | Numerical operations |

| Pandas | Experimental data processing |

| Matplotlib | Research figure generation |

| SciPy | Scientific computing |

| Streamlit | Application framework dependency |

| Pytest | Automated testing |

---

## 6. Running the Algorithms

The project provides exact and randomized solving components.

The randomized solver can be called programmatically.

### Example: Randomized Solver

```python

import networkx as nx

from kidneylink.randomized\_solver import solve\_randomized

graph = nx.DiGraph()

graph.add\_node("A1", node\_type="altruistic")

graph.add\_node("P1", node\_type="pair")

graph.add\_node("P2", node\_type="pair")

graph.add\_edges\_from(\[

&#x20;   ("A1", "P1"),

&#x20;   ("P1", "P2"),

])

result = solve\_randomized(

&#x20;   graph=graph,

&#x20;   altruistic\_donors={"A1"},

&#x20;   target=2,

&#x20;   max\_cycle\_length=2,

&#x20;   max\_path\_length=2,

&#x20;   repetitions=100,

&#x20;   base\_seed=42,

)

print("Decision:", result.status)

print("Patients covered:", result.patients\_covered)

print("Attempts:", result.attempts)

print("Validation:", result.validation\_passed)

print("Execution time:", result.elapsed\_seconds)

```

A successful result contains the reconstructed exchange structures and the seed associated with the successful coloring.

**Important:** A randomized NO result means that no feasible solution was discovered within the configured repetition budget. It does not constitute an absolute proof of infeasibility.

---

## 7. Experimental Evaluation

The project includes experiments designed to evaluate algorithmic correctness, randomized reliability, computational performance, and scalability.

The experimental evaluation uses generated directed compatibility graphs with controlled graph sizes, edge probabilities, target values, and random seeds.

### 7.1 Scalability Experiment

The final scalability experiment contains:

- 720 total executions.

- 8 different graph sizes.

- 90 executions per graph size.

- Graph sizes ranging from 6 to 40 donor-recipient pairs.

- Different compatibility edge probabilities.

- Randomized solver execution.

- Solution reconstruction and validation.

- Exact solver comparisons where computationally feasible.

### Overall Results

| Metric | Result |

|---|---:|

| Total executions | 720 |

| Randomized YES | 689 |

| Randomized NO | 31 |

| Validated YES | 689 |

| Exact comparisons | 186 |

| Exact feasible instances | 155 |

| Exact infeasible instances | 31 |

| False positives | 0 |

| False negatives | 0 |

| Exact agreement | 100% |

The randomized solver achieved 100% agreement with the exact solver across the 186 instances that were compared.

This result demonstrates strong empirical agreement on the evaluated subset. It does not establish that the randomized algorithm is always correct for every possible graph.

### 7.2 Results by Graph Size

| Number of pairs | Executions | Success rate |

|---:|---:|---:|

| 6 | 90 | 78.89% |

| 8 | 90 | 93.33% |

| 10 | 90 | 93.33% |

| 15 | 90 | 100% |

| 20 | 90 | 100% |

| 25 | 90 | 100% |

| 30 | 90 | 100% |

| 40 | 90 | 100% |

These are observed success rates for the generated instances and experimental parameters, not theoretical success guarantees.

### 7.3 Repetition Sensitivity

A separate experiment evaluated the influence of the randomized repetition budget.

The tested repetition budgets were:

- 10

- 25

- 50

- 100

- 200

Each budget was evaluated over 50 executions.

The recorded results showed:

- 12 randomized YES results.

- 38 randomized NO results.

- Zero false positives.

- Zero false negatives.

The experiment provides a basis for examining how repetition budgets affect the observed randomized performance.

### 7.4 Independent Solution Validation

Every positive randomized solution is reconstructed and independently validated.

The validation process checks the structural and graph constraints before accepting a positive result.

This provides an additional correctness safeguard and ensures that reported positive solutions correspond to actual feasible exchange structures.

---

## 8. Research Figures

The project includes six generated research figures, saved at 300 DPI.

All figures are located in:

`results/figures/`

### Figure 1 – Randomized Success Rate

!\[Figure 1](results/figures/figure\_1\_success\_rate.png)

### Figure 2 – Runtime Performance

!\[Figure 2](results/figures/figure\_2\_runtime.png)

### Figure 2b – Runtime by Decision Outcome

!\[Figure 2b](results/figures/figure\_2b\_runtime\_by\_decision.png)

### Figure 3 – Success Rate Heatmaps

!\[Figure 3](results/figures/figure\_3\_success\_heatmaps.png)

### Figure 4 – Repetition Sensitivity

!\[Figure 4](results/figures/figure\_4\_repetition\_sensitivity.png)

### Figure 5 – Memory Consumption

!\[Figure 5](results/figures/figure\_5\_memory.png)

These figures support the analysis of randomized reliability, runtime, graph configuration sensitivity, repetition behavior, and memory consumption.

---

## 9. Automated Testing and Code Quality

The project includes automated unit and integration tests using Pytest.

The final test execution produced:

| Metric | Result |

|---|---:|

| Total tests | 121 |

| Passed | 121 |

| Failed | 0 |

| Overall code coverage | 92% |

Code coverage was measured for the `kidneylink` package.

### Run All Tests

```bash

pytest -v

```

### Run Tests with Coverage

Install the additional testing dependency:

```bash

pip install pytest-cov

```

Then execute:

```bash

pytest --cov=kidneylink --cov-report=term-missing

```

### Compile Python Modules

```bash

python -m compileall -q kidneylink experiments tests

```

The test suite covers graph handling, color coding, colorful structures, dynamic programming, exact solving, randomized solving, solution validation, and unified solver integration.

---

## 10. Project Structure

```text

KidneyLink\_Project/

â”‚

â”œâ”€â”€ data/

â”‚

â”œâ”€â”€ docs/

â”‚   â””â”€â”€ ALGORITHM\_SPEC.md

â”‚

â”œâ”€â”€ experiments/

â”‚   â”œâ”€â”€ differential\_testing.py

â”‚   â”œâ”€â”€ randomized\_reliability.py

â”‚   â”œâ”€â”€ repetition\_sensitivity.py

â”‚   â”œâ”€â”€ repetition\_sensitivity\_sparse.py

â”‚   â”œâ”€â”€ scalability\_experiment.py

â”‚   â”œâ”€â”€ final\_results\_analysis.py

â”‚   â””â”€â”€ generate\_research\_figures.py

â”‚

â”œâ”€â”€ kidneylink/

â”‚   â”œâ”€â”€ graph.py

â”‚   â”œâ”€â”€ color\_coding.py

â”‚   â”œâ”€â”€ colorful\_structures.py

â”‚   â”œâ”€â”€ dynamic\_programming.py

â”‚   â”œâ”€â”€ exact\_solver.py

â”‚   â”œâ”€â”€ randomized\_solver.py

â”‚   â”œâ”€â”€ solution\_validation.py

â”‚   â”œâ”€â”€ unified\_solver.py

â”‚   â”œâ”€â”€ k\_path.py

â”‚   â”œâ”€â”€ long\_path.py

â”‚   â”œâ”€â”€ long\_path\_fpt.py

â”‚   â””â”€â”€ long\_cycle\_fpt.py

â”‚

â”œâ”€â”€ results/

â”‚   â”œâ”€â”€ figures/

â”‚   â”œâ”€â”€ differential\_results.csv

â”‚   â”œâ”€â”€ reliability\_summary.csv

â”‚   â”œâ”€â”€ reliability\_trials.csv

â”‚   â”œâ”€â”€ final\_scalability\_overall.csv

â”‚   â”œâ”€â”€ final\_scalability\_by\_size.csv

â”‚   â”œâ”€â”€ final\_scalability\_by\_configuration.csv

â”‚   â”œâ”€â”€ final\_repetition\_analysis.csv

â”‚   â””â”€â”€ scalability\_trials.csv

â”‚

â”œâ”€â”€ tests/

â”‚   â”œâ”€â”€ test\_graph.py

â”‚   â”œâ”€â”€ test\_color\_coding.py

â”‚   â”œâ”€â”€ test\_colorful\_structures.py

â”‚   â”œâ”€â”€ test\_dynamic\_programming.py

â”‚   â”œâ”€â”€ test\_dynamic\_programming\_witness.py

â”‚   â”œâ”€â”€ test\_exact\_solver.py

â”‚   â”œâ”€â”€ test\_randomized\_solver.py

â”‚   â”œâ”€â”€ test\_solution\_validation.py

â”‚   â””â”€â”€ test\_unified\_solver.py

â”‚

â”œâ”€â”€ requirements.txt

â”œâ”€â”€ README.md

â””â”€â”€ .gitignore

```

The listing highlights the main project files; some additional experiment scripts and test modules are omitted for readability.

---

## 11. Limitations

The project has several limitations:

1\. The randomized algorithm can return NO when a feasible solution exists but was not discovered within the configured repetition budget.

2\. Exact optimization is computationally expensive for larger instances and is therefore used as a reference on a subset of experimental instances.

3\. The experiments use generated compatibility graphs rather than real-world clinical kidney exchange data.

4\. Experimental performance depends on graph density, target values, random seeds, and algorithm parameters.

5\. The current implementation is an academic algorithmic prototype and is not intended for direct clinical deployment.

---

## 12. Future Work

Potential extensions include:

- Evaluation using real-world kidney exchange datasets.

- More extensive randomized reliability experiments.

- Optimization of dynamic programming and colorful structure detection.

- Comparison with additional kidney exchange algorithms.

- Evaluation under different graph density distributions.

- Investigation of parallel random coloring executions.

- Development of a more comprehensive interactive application.

---

## 13. Conclusion

KidneyLink implements a randomized color-coding-based FPT approach to the Kidney Exchange Problem, supported by an exact reference solver and independent solution validation.

The experimental evaluation demonstrates successful reconstruction of feasible exchange structures, strong agreement with the exact solver on the evaluated instances, and systematic analysis of randomized performance and scalability.

The project provides an implementation and experimental framework for studying parameterized algorithms in kidney exchange optimization.

---

## 14. References

Maiti, A., & Dey, P. (2022). Parameterized Algorithms for Kidney Exchange. *Proceedings of the Thirty-First International Joint Conference on Artificial Intelligence (IJCAI-22)*, 405–411.

https://doi.org/10.24963/ijcai.2022/58

Official publication:

https://www.ijcai.org/proceedings/2022/0058.pdf

---
