"""Descriptive metrics that avoid rating duplication from repeat enrollments."""

from __future__ import annotations

import numpy as np
import pandas as pd


def unique_course_ratings(integrated: pd.DataFrame) -> pd.DataFrame:
    """Return one record per course, regardless of its transaction count."""
    columns = ["CourseID", "CourseName", "CourseCategory", "CourseLevel", "CourseRating"]
    return integrated[columns].drop_duplicates("CourseID")


def instructor_summary(teachers: pd.DataFrame, integrated: pd.DataFrame) -> pd.DataFrame:
    """Combine instructor profiles with transaction counts and unique-course ratings."""
    pairs = integrated.drop_duplicates(["TeacherID", "CourseID"])
    course_means = pairs.groupby("TeacherID", dropna=False)["CourseRating"].mean().rename("AverageCourseRating")
    enrollments = integrated.groupby("TeacherID").size().rename("Enrollments")
    result = teachers.merge(course_means, on="TeacherID", how="left")
    result = result.merge(enrollments, on="TeacherID", how="left")
    result["Enrollments"] = result["Enrollments"].fillna(0).astype(int)
    return result


def rating_tiers(summary: pd.DataFrame) -> pd.Series:
    """Assign low/medium/high tiers using the selected cohort's rating tertiles."""
    ratings = summary["TeacherRating"]
    valid = ratings.dropna()
    if valid.empty:
        return pd.Series("Unrated", index=summary.index, dtype="string")
    lower, upper = valid.quantile([1 / 3, 2 / 3]).tolist()
    tiers = pd.Series("Unrated", index=summary.index, dtype="string")
    if lower == upper:
        tiers.loc[ratings.notna()] = "Medium"
        return tiers
    tiers.loc[ratings.notna() & (ratings <= lower)] = "Low"
    tiers.loc[ratings.notna() & (ratings > lower) & (ratings < upper)] = "Medium"
    tiers.loc[ratings.notna() & (ratings >= upper)] = "High"
    return tiers


def calculate_kpis(summary: pd.DataFrame, courses: pd.DataFrame, transactions: pd.DataFrame) -> dict[str, float | int]:
    """Calculate dashboard KPIs; custom metric definitions are documented in the README."""
    teacher_ratings = summary["TeacherRating"].dropna()
    course_ratings = unique_course_ratings(courses)["CourseRating"].dropna()
    rating_sd = teacher_ratings.std(ddof=1) if len(teacher_ratings) > 1 else np.nan
    rating_mean = teacher_ratings.mean() if len(teacher_ratings) else np.nan
    consistency = (
        100 / (1 + rating_sd / abs(rating_mean))
        if pd.notna(rating_sd) and pd.notna(rating_mean) and rating_mean != 0
        else np.nan
    )
    eligible = summary[["YearsOfExperience", "TeacherRating"]].dropna()
    experience_correlation = (
        eligible["YearsOfExperience"].corr(eligible["TeacherRating"])
        if len(eligible) >= 2
        and eligible["YearsOfExperience"].nunique() > 1
        and eligible["TeacherRating"].nunique() > 1
        else np.nan
    )
    tiers = rating_tiers(summary)
    high_enrollments = summary.loc[tiers == "High", "Enrollments"]
    overall_enrollment = summary["Enrollments"].mean() if len(summary) else np.nan
    enrollment_ratio = (
        high_enrollments.mean() / overall_enrollment
        if len(high_enrollments) and pd.notna(overall_enrollment) and overall_enrollment != 0
        else np.nan
    )
    return {
        "total_instructors": int(summary["TeacherID"].nunique()),
        "total_courses": int(courses["CourseID"].nunique()),
        "total_enrollments": int(transactions["TransactionID"].nunique()),
        "average_teacher_rating": float(rating_mean) if pd.notna(rating_mean) else np.nan,
        "average_course_rating": float(course_ratings.mean()) if len(course_ratings) else np.nan,
        "rating_consistency_index": float(consistency) if pd.notna(consistency) else np.nan,
        "experience_impact_score": float(experience_correlation * 100) if pd.notna(experience_correlation) else np.nan,
        "enrollment_influence_ratio": float(enrollment_ratio) if pd.notna(enrollment_ratio) else np.nan,
    }