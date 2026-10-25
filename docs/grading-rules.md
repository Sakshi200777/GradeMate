# GradeMate Grading & Calculation Rules

## 1. Mathematical Foundations

Grade Point Average (GPA) calculations must be mathematically exact, fully reproducible, and transparent to students. Floating-point numbers (`float`) in computers use binary representations (IEEE 754) which introduce rounding inaccuracies (such as `0.1 + 0.2 = 0.30000000000000004`). In an academic management tool, such inaccuracies are unacceptable.

GradeMate uses Python's built-in `decimal.Decimal` module for all grade points, credits, totals, and quotient operations.

---

## 2. Semester Grade Point Average (SGPA)

For any semester with $N$ credited subjects:

$$\text{SGPA} = \frac{\sum_{i=1}^{N} (\text{Credits}_i \times \text{GradePoints}_i)}{\sum_{i=1}^{N} \text{Credits}_i}$$

### Rules and Edge Cases:
1. **Total Credits Must Be Positive:** If $\sum \text{Credits}_i = 0$, SGPA is undefined (`None` or zero depending on display context; clearly labeled as incomplete).
2. **Audit or Non-Credited Courses:** Subjects with credit value of 0 or marked as audit/pass-fail without credit weight do not contribute to total credits or grade points in the denominator.
3. **Rounding Policy:** Standard half-up rounding (`decimal.ROUND_HALF_UP`) to two decimal places (e.g., `8.745 -> 8.75`, `8.744 -> 8.74`), configurable per scheme.

---

## 3. Cumulative Grade Point Average (CGPA)

CGPA represents cumulative performance across multiple semesters. In credit-weighted systems (CBCS, US standard):

$$\text{CGPA} = \frac{\sum_{j=1}^{M} \left( \sum_{i=1}^{N_j} (\text{Credits}_{j,i} \times \text{GradePoints}_{j,i}) \right)}{\sum_{j=1}^{M} \left( \sum_{i=1}^{N_j} \text{Credits}_{j,i} \right)}$$

Equivalently, using semester totals:

$$\text{CGPA} = \frac{\sum_{j=1}^{M} (\text{SemesterCredits}_j \times \text{SGPA}_j)}{\sum_{j=1}^{M} \text{SemesterCredits}_j}$$

> **Important:** CGPA is **not** an unweighted arithmetic mean of semester SGPAs unless every semester has the exact same total credits. GradeMate computes the true credit-weighted cumulative aggregate.

---

## 4. Supported Configurable Grading Schemes

GradeMate does not hardcode a single grading scale. The platform comes with standard presets and allows user-customized schemes:

### Preset A: Indian UGC / CBCS 10-Point Scale
Widely used across Indian universities (Delhi University, Anna University, VTU, Mumbai University, AKTU, etc.):

| Letter Grade | Description | Grade Point | Marks Range (Typical) |
|---|---|---|---|
| O | Outstanding | 10.0 | 90 - 100 |
| A+ | Excellent | 9.0 | 80 - 89 |
| A | Very Good | 8.0 | 70 - 79 |
| B+ | Good | 7.0 | 60 - 69 |
| B | Above Average | 6.0 | 50 - 59 |
| C | Average | 5.0 | 45 - 49 |
| P | Pass | 4.0 | 40 - 44 |
| F | Fail | 0.0 | 0 - 39 |
| Ab | Absent | 0.0 | 0 |

### Preset B: US Standard 4.0 Scale
Standard collegiate 4.0 system:

| Letter Grade | Grade Point | Typical Percentage |
|---|---|---|
| A+ / A | 4.0 | 93 - 100 |
| A- | 3.7 | 90 - 92 |
| B+ | 3.3 | 87 - 89 |
| B | 3.0 | 83 - 86 |
| B- | 2.7 | 80 - 82 |
| C+ | 2.3 | 77 - 79 |
| C | 2.0 | 73 - 76 |
| C- | 1.7 | 70 - 72 |
| D+ | 1.3 | 67 - 69 |
| D | 1.0 | 60 - 66 |
| F | 0.0 | 0 - 59 |

### Preset C: Custom Scale
Users can define:
- Scale maximum (e.g. 10.0, 4.0, 5.0, 7.0).
- Custom grade letters and point values.
- Optional percentage marks thresholds.

---

## 5. Academic Planner ("What-If" Analysis)

Students frequently want to know: *"What SGPA do I need in my upcoming semester to achieve a target CGPA of $T$?"*

Let:
- $C_{\text{curr}}$ = Current total completed credits.
- $\text{CGPA}_{\text{curr}}$ = Current cumulative GPA.
- $C_{\text{new}}$ = Projected credits for the upcoming semester.
- $T$ = Desired target CGPA.
- $S_{\text{req}}$ = Required SGPA in the upcoming semester.

The formula:

$$T = \frac{(C_{\text{curr}} \times \text{CGPA}_{\text{curr}}) + (C_{\text{new}} \times S_{\text{req}})}{C_{\text{curr}} + C_{\text{new}}}$$

Solving for $S_{\text{req}}$:

$$S_{\text{req}} = \frac{T \times (C_{\text{curr}} + C_{\text{new}}) - (C_{\text{curr}} \times \text{CGPA}_{\text{curr}})}{C_{\text{new}}}$$

### Feasibility Checks:
- If $S_{\text{req}} > \text{MaxGradePoint}$ (e.g. $> 10.0$ or $> 4.0$):
  **Status: Mathematically Impossible.** The system warns the student with full mathematical clarity.
- If $S_{\text{req}} \le 0$:
  **Status: Already Achieved / Guaranteed.** The student will meet the target even with minimum passing marks.
- Otherwise:
  **Status: Feasible.** The required SGPA is displayed with recommended grade combinations.
