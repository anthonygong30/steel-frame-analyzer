# steel-frame-analyzer
# 2D Steel Portal Frame Lateral Drift & Bracing Optimizer

An interactive Python finite element analysis (FEA) tool built with `anastruct` and `matplotlib` that automates the preliminary structural design of multi-story steel portal frames under combined gravity and lateral wind loads.

Rather than evaluating a single frame manually, the tool runs **32 automated FEA simulations** across 8 real AISC W-shapes (`W10x19` through `W18x55`), two lateral force-resisting systems (Unbraced Moment Frame vs. Cross-Braced Frame), and two wind zones to identify the lightest steel design meeting both serviceability (**H/400** roof drift) and strength (**0.6 Fy** bending stress) limits.

### Key Findings (2-Story, 8 m Tall × 6 m Span Frame)
* **Inland Moderate Wind:** Diagonal `L3x3x1/4` cross-bracing reduces required steel weight by **80.6 kg (7.4% lighter)** (`W12x26` unbraced vs. `W10x19` braced).
* **Coastal Hurricane Wind:** Cross-bracing reduces required steel weight by **579.0 kg (36.6% lighter)** (`W14x38` unbraced vs. `W10x19` braced).
* **Drift Reduction (W12x26, Coastal):** Adding cross-bracing cuts roof lateral drift from **31.48 mm** (FAIL) down to **2.40 mm** (PASS)—a **92.4% reduction** in sway.

![Steel Weight vs. Roof Lateral Drift](images/tradeoff_weight_vs_drift.png)

---

## 1. FEA Solver Verification (Hand Calculation Benchmark)

Before running multi-story frame optimizations, the `anastruct` solver was benchmarked against the exact Euler-Bernoulli cantilever deflection formula ($\delta = \frac{PL^3}{3EI}$) for a fixed-base `W12x26` column ($L = 4.0\text{ m}$, $P = 25.0\text{ kN}$, $E = 200\text{ GPa}$).

| Method | Tip Deflection (mm) | Percent Difference |
| :--- | :---: | :---: |
| Hand Calculation ($PL^3 / 3EI$) | 31.4095 | — |
| `anastruct` FEA Result | 31.4095 | **0.0000%** |

---

## 2. Automated Optimization Results

**Design Criteria (ASTM A992 Steel, $E = 200\text{ GPa}$, $F_y = 345\text{ MPa}$):**
* **Roof Drift Limit ($H/400$):** $20.0\text{ mm}$
* **Simplified ASD Bending Stress Limit ($0.6 F_y$):** $207.0\text{ MPa}$
* **Gravity Loads:** $20\text{ kN/m}$ (Floor 1) and $15\text{ kN/m}$ (Roof)
* **Diagonal Bracing:** `L3x3x1/4` steel angles modeled as pinned truss elements

### Summary Comparison: Lightest Passing Designs

| Wind Zone | Lateral Loads ($F_1, F_2$) | Lightest Passing Unbraced | Lightest Passing Braced | Steel Weight Saved |
| :--- | :---: | :--- | :--- | :---: |
| **Inland (Moderate)** | 18 kN, 12 kN | `W12x26` (1,083.6 kg, 15.72 mm) | `W10x19` (1,003.0 kg, 1.26 mm) | **80.6 kg (7.4%)** |
| **Coastal (Hurricane)** | 36 kN, 24 kN | `W14x38` (1,582.0 kg, 16.73 mm) | `W10x19` (1,003.0 kg, 2.59 mm) | **579.0 kg (36.6%)** |

### Full Coastal Hurricane Zone Run (`F1 = 36 kN`, `F2 = 24 kN`)

| Section | System | Weight (kg) | Roof Drift (mm) | Peak Stress (MPa) | Status |
| :--- | :--- | :---: | :---: | :---: | :---: |
| W10x19 | Unbraced | 792.4 | 66.54 | 371.6 | FAIL |
| W12x22 | Unbraced | 915.6 | 41.16 | 275.0 | FAIL |
| W12x26 | Unbraced | 1083.6 | 31.48 | 209.1 | FAIL |
| W14x30 | Unbraced | 1248.8 | 22.12 | 166.2 | FAIL |
| **W14x38** | **Unbraced** | **1582.0** | **16.73** | **127.8** | **PASS** |
| W16x40 | Unbraced | 1666.0 | 12.42 | 107.8 | PASS |
| W16x50 | Unbraced | 2083.2 | 9.79 | 85.9 | PASS |
| W18x55 | Unbraced | 2290.4 | 7.26 | 70.9 | PASS |
| **W10x19** | **Braced** | **1003.0** | **2.59** | **180.0** | **PASS** |
| W12x22 | Braced | 1126.2 | 2.49 | 136.2 | PASS |
| W12x26 | Braced | 1294.2 | 2.40 | 105.4 | PASS |
| W14x30 | Braced | 1459.4 | 2.30 | 86.2 | PASS |
| W14x38 | Braced | 1792.6 | 2.19 | 68.1 | PASS |
| W16x40 | Braced | 1876.6 | 2.09 | 59.6 | PASS |
| W16x50 | Braced | 2293.8 | 1.98 | 49.1 | PASS |
| W18x55 | Braced | 2501.0 | 1.84 | 42.5 | PASS |

---

## 3. Structural Behavior Visuals (`W12x26` — Coastal Wind)

### Unbraced Moment Frame Sway (31.48 mm — FAIL)
![Unbraced W12x26 Sway](images/coastal_unbraced_w12x26_sway.png)

### Cross-Braced Frame Sway (2.40 mm — PASS)
![Braced W12x26 Sway](images/coastal_braced_w12x26_sway.png)

### Cross-Braced Frame Bending Moment Diagram
![Braced W12x26 Moment](images/coastal_braced_w12x26_moment.png)

---

## 4. Physical Scale-Model Validation *(In Progress)*

To experimentally validate the FEA drift-reduction trend, a **1:30 scale balsa wood portal frame** (`1/4" × 1/4"` strips with rigid gusseted joints) is being constructed and load-tested on a tabletop sway rig.

| Applied Load (g) | Unbraced Sway (mm) | Braced Sway (mm) | Experimental Drift Reduction (%) |
| :---: | :---: | :---: | :---: |
| 50 g | *Pending* | *Pending* | *Pending* |
| 100 g | *Pending* | *Pending* | *Pending* |

*Photos of the physical test rig and experimental error analysis will be added once testing is complete.*

---

## 5. How to Run

```bash
pip install -r requirements.txt
python frame_analysis.py
```

When prompted, choose between two modes:
* **Mode 1 (Default Portfolio Benchmark):** Reproduces the 2-story Inland vs. Coastal 32-case optimization and exports all 4 charts to `images/`.
* **Mode 2 (Custom Building Mode):** Prompts for custom number of stories (1–6), story height, bay span, and lateral wind load, then outputs the lightest passing unbraced and braced AISC sections along with a custom trade-off chart.

---

## 6. Model Assumptions & Limitations
* **2D Linear-Elastic Analysis:** Evaluates a single interior 2D frame plane without 3D torsional or diaphragm effects.
* **No Second-Order (P-Delta) or Buckling Checks:** Strength is checked via a simplified elastic bending stress limit ($0.6 F_y$); axial-flexural interaction, column buckling, and brace compression buckling are not modeled.
* **Idealized Supports & Connections:** Column bases are modeled as fully fixed, main beam-column joints as fully rigid, and diagonal braces as idealized pinned truss elements.
* **Illustrative Lateral Loads:** Wind forces represent simplified equivalent static point loads rather than full ASCE 7 exposure and gust-effect calculations.
