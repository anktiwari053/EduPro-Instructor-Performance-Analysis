# Instructor Performance and Course Quality Evaluation on EduPro

## Abstract

This project establishes a reproducible framework for examining instructor ratings, course ratings, instructor experience, expertise, course characteristics, and enrollment activity on the EduPro online learning platform. Three workbook tables (Teachers, Courses, and Transactions) are validated and linked using their identifiers. Rating analyses use distinct courses or instructor-course assignments, while enrollments use distinct transaction identifiers. A Streamlit dashboard supports cohort filters and descriptive visual analysis. No source workbook accompanied this project, so no numerical results, statistical significance claims, or platform-wide conclusions are reported here. Findings must be completed from an authorized EduPro extract.

## 1. Introduction

Online learning quality depends on course design, instructional practice, and learner engagement. A transparent measurement framework can help a platform identify effective practice, investigate quality gaps, and direct support where it may be useful. This project provides EduPro with a practical analytical workflow and a dashboard for reviewing instructor and course indicators.

## 2. Background and Context

EduPro has multiple instructors and courses with learner activity captured in transaction records. Instructor and course ratings are supplied as separate attributes, while transactions connect courses to instructors and record enrollment events. These tables have different grains: instructor, course, and transaction. Treating every joined row as an independent rating would over-weight popular courses and instructors, so the analysis preserves the appropriate unit for each measure.

## 3. Problem Statement

EduPro lacks a structured, data-driven framework for identifying high-quality courses and instructors, describing rating patterns by experience and expertise, comparing course categories and levels, reviewing enrollment patterns, and identifying instructors who may benefit from additional support. The analysis is intended to inform review and improvement, not to make unqualified judgments about individual teaching ability.

## 4. Project Objectives

1. Integrate instructor, course, and transaction data with validated identifiers.
2. Describe instructor profiles, experience, expertise, and ratings.
3. Compare course ratings across categories and levels.
4. Measure instructor-level experience and rating associations.
5. Compare valid enrollment counts across rating tiers.
6. Provide interactive cohort filters and exportable cleaned data.
7. Document limitations and avoid presenting descriptive association as causation.

## 5. Dataset Description

The Teachers table contains `TeacherID`, `TeacherName`, `Age`, `Gender`, `Expertise`, `YearsOfExperience`, and `TeacherRating`. The Courses table contains `CourseID`, `CourseName`, `CourseCategory`, `CourseLevel`, and `CourseRating`. The Transactions table contains `TransactionID`, `CourseID`, and `TeacherID`. The expected workbook contains sheets named Teachers, Courses, and Transactions. The number of records, observation period, rating scale, missingness, and source-system definitions must be documented from the actual extract; they are not available in the current workspace.

## 6. Methodology

The Python pipeline validates required columns, removes exact duplicate rows, checks primary-key uniqueness, validates transaction foreign keys, and joins valid transaction rows to instructor and course lookups. Ambiguous duplicate primary keys stop processing. Missing ratings are excluded from rating calculations without imputation. Instructor-level measures use one row per instructor; course-level measures use one row per course; expertise comparisons use unique instructor-course assignments; enrollments count distinct valid transactions.

Exploratory analysis includes demographic and experience distributions, instructor-rating summaries, course ratings by category and level, experience scatter plots and correlations, instructor-expertise summaries, rating-tier comparisons, and enrollment distributions. Tertile boundaries for teacher-rating tiers are calculated from the selected cohort. Experience bands support visual inspection of possible plateaus but do not determine a causal or universal experience threshold.

## 7. Data Cleaning and Integration

The loader checks the three required sheets and their specified columns. It records exact duplicate rows and missing primary identifiers, removes those records, and rejects conflicting duplicate primary identifiers. Transactions referring to nonexistent teachers or courses are excluded and counted in the quality report. Ratings are parsed as numeric values; values that cannot be parsed become missing and are excluded from averages. The integrated table retains valid transaction-level rows for enrollment analysis. ID fields should be stored consistently in the source workbook, preferably as text to preserve leading zeroes.

## 8. Exploratory Data Analysis

The dashboard provides age, gender, experience, and expertise distributions; a top and lowest-rated instructor table; teacher-rating and course-rating scatter plots against experience; rating correlations; course rating comparisons by category and level; a category-by-level heatmap; expertise-level course-rating comparisons; and enrollment comparisons by teacher-rating tier. All tables and charts respond to the selected filters. For ratings, repeated transactions do not create repeated observations.

## 9. Statistical Analysis

The principal association statistic is Pearson's correlation for complete instructor-level pairs. The experience impact score is this correlation multiplied by 100. The dashboard also shows an instructor-level correlation matrix when enough data are available. These are exploratory descriptive statistics: this project does not claim statistical significance, estimate causal effects, or infer population-wide differences from a convenience extract. If formal inference is required, the study design, sampling process, rating scale, missing-data mechanism, independence assumptions, and multiple comparisons should be reviewed before selecting tests and confidence intervals.

## 10. Results and Findings

**Empirical findings are pending.** No EduPro workbook was supplied, so the application has not calculated dataset-specific results. No instructor, expertise area, course category, course level, experience threshold, rating relationship, or enrollment pattern can responsibly be identified as high- or low-performing from the project files alone. After analysis, report the extract date and size, data-quality exclusions, selected filters, denominators, descriptive values, correlations, and uncertainty. Do not copy dashboard values without stating the cohort and unit of analysis.

## 11. Recommendations

After real data are analyzed, use the results to prioritize structured course review and instructor support, not automatic personnel decisions. Validate rating definitions and minimum response thresholds; investigate low course ratings with learner feedback and course audits; share effective course-design practices; and monitor outcomes over time. Review enrollment patterns alongside course availability, promotion, learner demographics, and exposure before attributing changes to instructor ratings.

## 12. Limitations

No actual workbook, time period, rating scale, sample definition, or learner-level attributes were supplied. Ratings may reflect response bias, small sample sizes, and differing course contexts. The transaction schema has no explicit enrollment date or completion status, so counts represent transaction records rather than necessarily unique learners, completed enrollments, or active learners. The dataset may not capture teaching quality directly. The dashboard is descriptive, not a causal evaluation, and filtered cohorts can be small or nonrepresentative.

## 13. Conclusion

The project provides a reproducible foundation for joining EduPro's instructor, course, and transaction records while protecting rating analysis from transaction duplication. The interactive dashboard can support exploratory review once populated with verified data. Dataset-derived conclusions remain open until an actual workbook is analyzed.

## 14. Future Scope

Future work could incorporate transaction dates and learner identifiers, response counts and rating provenance, course completion and repeat-enrollment outcomes, learner feedback, and time-based instructor/course trends. With an appropriate sampling and evaluation design, longitudinal or multilevel models could distinguish instructor, course, and learner effects. Any such expansion should include privacy controls, minimum-group reporting thresholds, and review by relevant education stakeholders.