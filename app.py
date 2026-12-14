"""Interactive EduPro instructor and course quality dashboard."""

from __future__ import annotations

import io

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from edupro.analysis import calculate_kpis, instructor_summary, rating_tiers, unique_course_ratings
from edupro.data import load_workbook, save_integrated_csv


st.set_page_config(page_title="EduPro Analytics", page_icon="E", layout="wide")
sns.set_theme(style="whitegrid", palette="muted")


def _show_chart(fig: plt.Figure) -> None:
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def _numeric_range(label: str, series: pd.Series) -> tuple[float, float] | None:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        st.sidebar.caption(f"{label}: no values available")
        return None
    low, high = float(values.min()), float(values.max())
    slider_high = high if high > low else low + 1.0
    return st.sidebar.slider(label, min_value=low, max_value=slider_high, value=(low, high))


def _range_is_narrowed(series: pd.Series, selected_range: tuple[float, float] | None) -> bool:
    values = pd.to_numeric(series, errors="coerce").dropna()
    return bool(
        selected_range
        and not values.empty
        and (selected_range[0] > values.min() or selected_range[1] < values.max())
    )


def _bar_chart(frame: pd.DataFrame, x: str, y: str, title: str, xlabel: str = "", ylabel: str = "Average rating") -> None:
    if frame.empty:
        st.info("No rated records match the selected filters.")
        return
    fig, axis = plt.subplots(figsize=(9, 4.2))
    sns.barplot(data=frame, x=x, y=y, ax=axis, color="#247a72", errorbar=None)
    axis.set(title=title, xlabel=xlabel or x, ylabel=ylabel)
    axis.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    _show_chart(fig)


def _correlation_chart(frame: pd.DataFrame) -> None:
    numeric = frame.select_dtypes(include="number").dropna(axis=1, how="all")
    if len(numeric) < 2 or numeric.shape[1] < 2:
        st.info("Not enough complete numeric data for a correlation matrix.")
        return
    correlations = numeric.corr(min_periods=2)
    fig, axis = plt.subplots(figsize=(7, 5))
    sns.heatmap(correlations, annot=True, fmt=".2f", cmap="vlag", center=0, vmin=-1, vmax=1, ax=axis)
    axis.set_title("Instructor-level Pearson correlations")
    fig.tight_layout()
    _show_chart(fig)


def _display_kpis(metrics: dict[str, float | int]) -> None:
    labels = [
        ("Instructors", "total_instructors", "{:,}"),
        ("Courses", "total_courses", "{:,}"),
        ("Enrollments", "total_enrollments", "{:,}"),
        ("Avg teacher rating", "average_teacher_rating", "{:.2f}"),
        ("Avg course rating", "average_course_rating", "{:.2f}"),
    ]
    columns = st.columns(len(labels))
    for column, (label, key, format_string) in zip(columns, labels):
        value = metrics[key]
        column.metric(label, format_string.format(value) if pd.notna(value) else "N/A")
    extra = st.columns(3)
    extra[0].metric("Rating consistency", f"{metrics['rating_consistency_index']:.1f}" if pd.notna(metrics["rating_consistency_index"]) else "N/A")
    extra[1].metric("Experience impact", f"{metrics['experience_impact_score']:.1f}" if pd.notna(metrics["experience_impact_score"]) else "N/A", help="Pearson correlation of experience and teacher rating multiplied by 100.")
    extra[2].metric("Enrollment influence ratio", f"{metrics['enrollment_influence_ratio']:.2f}" if pd.notna(metrics["enrollment_influence_ratio"]) else "N/A", help="Mean enrollments per high-rating-tier instructor divided by the overall mean.")


def _chart_scatter(data: pd.DataFrame, x: str, y: str, title: str, hue: str | None = None) -> None:
    usable = data[[x, y] + ([hue] if hue else [])].dropna()
    if usable.empty:
        st.info("No records match the selected filters.")
        return
    fig, axis = plt.subplots(figsize=(7, 4.2))
    sns.scatterplot(data=usable, x=x, y=y, hue=hue, ax=axis, alpha=0.8)
    axis.set_title(title)
    fig.tight_layout()
    _show_chart(fig)


def main() -> None:
    st.title("EduPro | Instructor & Course Quality")
    st.caption("Evidence-led monitoring of teaching quality, course ratings, and learner enrollment.")
    upload = st.sidebar.file_uploader("Upload the EduPro Excel workbook", type=["xlsx", "xlsm"])
    st.sidebar.caption("Required sheets: Teachers, Courses, Transactions.")
    if upload is None:
        st.info("Upload a workbook to calculate dashboard results. No example or fabricated data is included.")
        st.markdown("Expected fields: `TeacherID`, `TeacherName`, `Age`, `Gender`, `Expertise`, `YearsOfExperience`, `TeacherRating`; `CourseID`, `CourseName`, `CourseCategory`, `CourseLevel`, `CourseRating`; and `TransactionID`, `CourseID`, `TeacherID`.")
        return

    try:
        data = load_workbook(io.BytesIO(upload.getvalue()))
    except (ValueError, KeyError) as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Workbook could not be processed: {exc}")
        return

    report = data.quality_report
    st.sidebar.success(f"Loaded {len(data.teachers):,} instructors, {len(data.courses):,} courses, and {len(data.transactions):,} valid enrollments.")
    with st.expander("Data quality report", expanded=False):
        st.json(report)
    if data.integrated.empty:
        st.warning("No valid transaction rows link to both an instructor and a course. Check the IDs in all three sheets.")
        return

    all_summary = instructor_summary(data.teachers, data.integrated)
    selected_expertise = st.sidebar.multiselect("Instructor expertise", sorted(data.teachers["Expertise"].dropna().astype(str).unique()))
    selected_gender = st.sidebar.multiselect("Gender", sorted(data.teachers["Gender"].dropna().astype(str).unique()))
    selected_category = st.sidebar.multiselect("Course category", sorted(data.courses["CourseCategory"].dropna().astype(str).unique()))
    selected_level = st.sidebar.multiselect("Course level", sorted(data.courses["CourseLevel"].dropna().astype(str).unique()))
    experience_range = _numeric_range("Experience range (years)", all_summary["YearsOfExperience"])
    teacher_rating_range = _numeric_range("Teacher rating range", all_summary["TeacherRating"])
    course_rating_range = _numeric_range("Course rating range", data.courses["CourseRating"])

    selected_teachers = all_summary.copy()
    if selected_expertise:
        selected_teachers = selected_teachers[selected_teachers["Expertise"].astype(str).isin(selected_expertise)]
    if selected_gender:
        selected_teachers = selected_teachers[selected_teachers["Gender"].astype(str).isin(selected_gender)]
    if _range_is_narrowed(all_summary["YearsOfExperience"], experience_range):
        selected_teachers = selected_teachers[selected_teachers["YearsOfExperience"].between(*experience_range)]
    if _range_is_narrowed(all_summary["TeacherRating"], teacher_rating_range):
        selected_teachers = selected_teachers[selected_teachers["TeacherRating"].between(*teacher_rating_range)]

    selected_courses = data.courses.copy()
    if selected_category:
        selected_courses = selected_courses[selected_courses["CourseCategory"].astype(str).isin(selected_category)]
    if selected_level:
        selected_courses = selected_courses[selected_courses["CourseLevel"].astype(str).isin(selected_level)]
    if _range_is_narrowed(data.courses["CourseRating"], course_rating_range):
        selected_courses = selected_courses[selected_courses["CourseRating"].between(*course_rating_range)]

    filtered = data.integrated[data.integrated["TeacherID"].isin(selected_teachers["TeacherID"])].copy()
    if selected_category:
        filtered = filtered[filtered["CourseCategory"].astype(str).isin(selected_category)]
    if selected_level:
        filtered = filtered[filtered["CourseLevel"].astype(str).isin(selected_level)]
    if _range_is_narrowed(data.courses["CourseRating"], course_rating_range):
        filtered = filtered[filtered["CourseRating"].between(*course_rating_range)]

    # Course filters constrain the instructor cohort as well as course/enrollment counts.
    course_filters_active = bool(
        selected_category
        or selected_level
        or _range_is_narrowed(data.courses["CourseRating"], course_rating_range)
    )
    if course_filters_active:
        selected_teachers = selected_teachers[selected_teachers["TeacherID"].isin(filtered["TeacherID"].unique())]
    instructor_filters_active = bool(
        selected_expertise
        or selected_gender
        or _range_is_narrowed(all_summary["YearsOfExperience"], experience_range)
        or _range_is_narrowed(all_summary["TeacherRating"], teacher_rating_range)
    )
    if instructor_filters_active:
        selected_courses = selected_courses[selected_courses["CourseID"].isin(filtered["CourseID"].unique())]
    summary = instructor_summary(selected_teachers.drop(columns=["AverageCourseRating", "Enrollments"], errors="ignore"), filtered)
    filtered_courses = unique_course_ratings(selected_courses)
    filtered_transactions = filtered[["TransactionID"]].drop_duplicates()
    metrics = calculate_kpis(summary, filtered_courses, filtered_transactions)

    overview, leaderboard, experience, courses_tab, expertise_tab, enrollment = st.tabs(
        ["Overview", "Instructor leaderboard", "Experience", "Course quality", "Expertise", "Enrollment"]
    )
    with overview:
        _display_kpis(metrics)
        left, right = st.columns(2)
        with left:
            if not summary["Age"].dropna().empty:
                fig, axis = plt.subplots(figsize=(7, 4))
                sns.histplot(summary, x="Age", bins="auto", ax=axis, color="#247a72")
                axis.set(title="Instructor age distribution", xlabel="Age", ylabel="Instructors")
                fig.tight_layout()
                _show_chart(fig)
            else:
                st.info("No age values match the filters.")
        with right:
            gender_counts = summary["Gender"].fillna("Unknown").value_counts().rename_axis("Gender").reset_index(name="Instructors")
            if not gender_counts.empty:
                fig, axis = plt.subplots(figsize=(7, 4))
                sns.barplot(data=gender_counts, x="Gender", y="Instructors", ax=axis, color="#d68b45", errorbar=None)
                axis.set_title("Instructor gender distribution")
                fig.tight_layout()
                _show_chart(fig)
        left, right = st.columns(2)
        with left:
            _bar_chart(summary.groupby("YearsOfExperience", as_index=False)["TeacherRating"].mean().dropna(), "YearsOfExperience", "TeacherRating", "Teacher rating by experience", "Years of experience")
        with right:
            _bar_chart(summary.groupby("Expertise", as_index=False)["TeacherRating"].mean().dropna(), "Expertise", "TeacherRating", "Average instructor rating by expertise", "Expertise")

    with leaderboard:
        columns = ["TeacherName", "Expertise", "YearsOfExperience", "TeacherRating", "AverageCourseRating", "Enrollments"]
        ranked = summary.sort_values(["TeacherRating", "AverageCourseRating"], ascending=False, na_position="last")
        left, right = st.columns(2)
        with left:
            st.subheader("Top 10 instructors")
            st.dataframe(ranked[columns].head(10), hide_index=True, use_container_width=True)
        with right:
            st.subheader("Lowest-rated instructors")
            lowest = summary.sort_values("TeacherRating", na_position="first").head(10)
            st.dataframe(lowest[columns], hide_index=True, use_container_width=True)
        st.download_button("Download filtered instructor table", summary[columns].to_csv(index=False), "instructor_performance.csv", "text/csv")

    with experience:
        left, right = st.columns(2)
        with left:
            _chart_scatter(summary, "YearsOfExperience", "TeacherRating", "Experience vs teacher rating")
        with right:
            _chart_scatter(summary, "YearsOfExperience", "AverageCourseRating", "Experience vs instructor course rating")
        _correlation_chart(summary[["YearsOfExperience", "TeacherRating", "AverageCourseRating", "Enrollments"]])
        experience_data = summary.dropna(subset=["YearsOfExperience"]).copy()
        if experience_data["YearsOfExperience"].nunique() > 1:
            experience_data["ExperienceBand"] = pd.cut(
                experience_data["YearsOfExperience"], bins=min(5, experience_data["YearsOfExperience"].nunique())
            )
            experience_bands = experience_data.groupby("ExperienceBand", observed=True)[
                ["TeacherRating", "AverageCourseRating"]
            ].mean().reset_index()
            fig, axis = plt.subplots(figsize=(8, 4.2))
            for rating_column in ("TeacherRating", "AverageCourseRating"):
                axis.plot(experience_bands["ExperienceBand"].astype(str), experience_bands[rating_column], marker="o", label=rating_column)
            axis.set(title="Mean ratings across experience bands", xlabel="Experience band", ylabel="Mean rating")
            axis.legend()
            axis.tick_params(axis="x", rotation=20)
            fig.tight_layout()
            _show_chart(fig)
        st.caption("Correlations and experience bands are descriptive, not causal. Bands help inspect possible plateaus; they do not establish an experience threshold.")

    with courses_tab:
        left, right = st.columns(2)
        with left:
            _bar_chart(filtered_courses.groupby("CourseCategory", as_index=False)["CourseRating"].mean().dropna(), "CourseCategory", "CourseRating", "Course rating by category", "Category")
        with right:
            _bar_chart(filtered_courses.groupby("CourseLevel", as_index=False)["CourseRating"].mean().dropna(), "CourseLevel", "CourseRating", "Course rating by level", "Level")
        level_gender = filtered.drop_duplicates(["TeacherID", "CourseID"])
        if not level_gender.empty:
            fig, axis = plt.subplots(figsize=(8, 4.5))
            sns.countplot(data=level_gender, x="CourseLevel", hue="Gender", ax=axis)
            axis.set(title="Instructor gender by course level", xlabel="Course level", ylabel="Instructor-course assignments")
            fig.tight_layout()
            _show_chart(fig)
        category_heat = filtered_courses.pivot_table(index="CourseCategory", columns="CourseLevel", values="CourseRating", aggfunc="mean")
        if not category_heat.empty:
            fig, axis = plt.subplots(figsize=(8, 4.5))
            sns.heatmap(category_heat, annot=True, fmt=".2f", cmap="YlGnBu", ax=axis)
            axis.set_title("Average course rating by category and level")
            fig.tight_layout()
            _show_chart(fig)

    with expertise_tab:
        expertise_course = filtered.drop_duplicates(["TeacherID", "CourseID"]).groupby("Expertise", as_index=False).agg(
            AverageCourseRating=("CourseRating", "mean"), InstructorCount=("TeacherID", "nunique")
        )
        _bar_chart(expertise_course, "Expertise", "AverageCourseRating", "Course ratings by instructor expertise", "Expertise")
        tiered = summary.copy()
        tiered["RatingTier"] = rating_tiers(tiered)
        needs_support = tiered[tiered["TeacherRating"].notna()].sort_values("TeacherRating").head(10)
        st.subheader("Potential support and training review")
        st.caption("These are the lowest observed teacher ratings in the filtered cohort, not a diagnosis of teaching ability.")
        st.dataframe(needs_support[["TeacherName", "Expertise", "YearsOfExperience", "TeacherRating", "AverageCourseRating", "Enrollments"]], hide_index=True, use_container_width=True)

    with enrollment:
        tiered = summary.copy()
        tiered["RatingTier"] = rating_tiers(tiered)
        left, right = st.columns(2)
        with left:
            _chart_scatter(tiered, "TeacherRating", "Enrollments", "Teacher rating vs enrollments", "RatingTier")
        with right:
            tier_means = tiered[tiered["RatingTier"] != "Unrated"].groupby("RatingTier", as_index=False)["Enrollments"].mean()
            _bar_chart(tier_means, "RatingTier", "Enrollments", "Mean enrollments by rating tier", "Teacher rating tier", "Mean enrollments")
        if not tiered.empty:
            fig, axis = plt.subplots(figsize=(8, 4.2))
            sns.histplot(tiered, x="Enrollments", bins="auto", ax=axis, color="#d68b45")
            axis.set(title="Enrollment distribution by instructor", xlabel="Transaction count", ylabel="Instructors")
            fig.tight_layout()
            _show_chart(fig)

    try:
        output_path = save_integrated_csv(data, "data/processed/integrated.csv")
        with open(output_path, "rb") as file:
            st.sidebar.download_button("Download cleaned integrated CSV", file, "edupro_integrated.csv", "text/csv")
    except OSError as exc:
        st.sidebar.warning(f"Could not save processed CSV: {exc}")


if __name__ == "__main__":
    main()