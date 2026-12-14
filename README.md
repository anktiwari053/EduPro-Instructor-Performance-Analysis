# Instructor Performance and Course Quality Evaluation on EduPro

This project analyzes instructor profiles, course ratings, and transaction-based enrollment counts. It includes a Streamlit dashboard, a reusable Excel data pipeline, focused tests, a research paper, and a government-stakeholder executive summary.

**No EduPro workbook was supplied with this project.** The app therefore starts without example metrics and does not make up findings. Upload your real workbook to see results. The downloadable cleaned CSV contains valid transaction-to-instructor-to-course links; data quality counts are shown in the app.

## Project layout

```text
app.py                    Streamlit dashboard
edupro/data.py            Excel loading, validation, cleaning, integration
edupro/analysis.py        Duplicate-safe metrics and instructor summaries
tests/test_analysis.py    Regression tests for core counting rules
data/raw/                 Place source workbooks here if desired
data/processed/           Cleaned integrated export after workbook upload
docs/research_paper.md    Research paper and empirical reporting framework
docs/executive_summary.md Government-facing summary
requirements.txt          Python dependencies
```

## Workbook format

Upload an `.xlsx` or `.xlsm` workbook with worksheets named `Teachers`, `Courses`, and `Transactions` (worksheet capitalization is ignored). Required columns:

| Worksheet | Required columns |
| --- | --- |
| Teachers | `TeacherID`, `TeacherName`, `Age`, `Gender`, `Expertise`, `YearsOfExperience`, `TeacherRating` |
| Courses | `CourseID`, `CourseName`, `CourseCategory`, `CourseLevel`, `CourseRating` |
| Transactions | `TransactionID`, `CourseID`, `TeacherID` |

Keep IDs consistent across sheets and preferably store them as text in Excel, especially if they contain leading zeroes. Ratings and age/experience fields should be numeric. Ratings outside the source platform's documented scale are not silently rescaled; check them against the data dictionary before interpretation.

## Install and run (Windows PowerShell)

1. Open a terminal in this project folder.
2. Create and activate an isolated environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install packages and launch the app:

   ```powershell
   python -m pip install -r requirements.txt
   streamlit run app.py
   ```

4. Open the local address printed by Streamlit and upload the workbook.

Run the focused checks with `python -m pytest -q`.

## Cleaning and counting rules

- Required columns are checked before analysis; exact duplicate source rows are removed and counted.
- Missing primary IDs are removed and counted. Conflicting duplicate primary IDs stop processing because the record cannot be resolved safely.
- Transaction rows pointing to an unknown teacher or course are removed and counted. Valid transactions are joined to each lookup table using many-to-one validation.
- Missing ratings remain missing. They are excluded from rating averages rather than filled in with invented values.
- Course-rating comparisons use one row per `CourseID`. An instructor's course rating uses one row per unique `(TeacherID, CourseID)` pair. Repeat purchases never add repeated rating observations.
- Enrollment counts use valid, distinct `TransactionID` rows. Instructor profiles with no valid matching transaction remain visible with zero enrollments when the cohort permits.
- Experience correlations use instructor-level records with complete values. They are descriptive and must not be interpreted as causal effects.

## KPI definitions

- **Average teacher rating:** arithmetic mean of nonmissing instructor ratings, one record per instructor.
- **Average course rating:** arithmetic mean of nonmissing ratings, one record per distinct course.
- **Rating consistency index:** `100 / (1 + CV)`, where `CV = sample standard deviation of instructor ratings / absolute mean instructor rating`. It is undefined when there are fewer than two rated instructors or the mean is zero. Higher values indicate less relative spread within the selected cohort; it is not a validated external benchmark.
- **Experience impact score:** Pearson correlation between years of experience and teacher rating multiplied by 100. It is a scaled descriptive association, not a causal impact or percentage improvement. It is undefined when there are too few complete observations or either variable is constant.
- **Enrollment influence ratio:** mean enrollments per instructor in the high teacher-rating tier divided by mean enrollments per instructor in the selected instructor cohort. High tier is rating at or above the cohort's 2/3 quantile; low tier is at or below its 1/3 quantile; the middle values form the medium tier. A ratio above 1 is an observed comparison, not proof ratings cause enrollment.
- **Totals:** distinct instructor IDs, distinct course IDs, and distinct valid transaction IDs after cleaning and filtering.

Filters define the analysis cohort; consequently the rating-tier cutoffs and custom KPIs can change as filters change. Empty or insufficient cohorts display `N/A` or an explanatory message.

## Deliverables

- [Research paper](docs/research_paper.md)
- [Executive summary](docs/executive_summary.md)

The written deliverables separate the planned analysis from actual findings. Populate the results section only after running the supplied workbook through the dashboard and documenting the selected cohort and data-quality report.