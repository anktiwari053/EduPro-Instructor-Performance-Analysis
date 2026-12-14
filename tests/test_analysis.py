import io

import pandas as pd
import pytest

from edupro.analysis import calculate_kpis, instructor_summary, rating_tiers, unique_course_ratings
from edupro.data import load_workbook, prepare_data


@pytest.fixture
def data():
    teachers = pd.DataFrame(
        {
            "TeacherID": ["T1", "T2"],
            "TeacherName": ["A", "B"],
            "Age": [30, 40],
            "Gender": ["F", "M"],
            "Expertise": ["Math", "Science"],
            "YearsOfExperience": [5, 10],
            "TeacherRating": [4.0, 5.0],
        }
    )
    courses = pd.DataFrame(
        {
            "CourseID": ["C1", "C2", "C3"],
            "CourseName": ["One", "Two", "Three"],
            "CourseCategory": ["Math", "Science", "Writing"],
            "CourseLevel": ["Beginner", "Advanced", "Beginner"],
            "CourseRating": [3.0, 5.0, 4.0],
        }
    )
    transactions = pd.DataFrame(
        {
            "TransactionID": ["X1", "X2", "X3"],
            "CourseID": ["C1", "C1", "C2"],
            "TeacherID": ["T1", "T1", "T2"],
        }
    )
    return prepare_data(teachers, courses, transactions)


def test_repeat_enrollments_do_not_duplicate_course_rating(data):
    assert len(data.integrated) == 3
    assert len(unique_course_ratings(data.integrated)) == 2
    summary = instructor_summary(data.teachers, data.integrated).set_index("TeacherID")
    assert summary.loc["T1", "AverageCourseRating"] == 3.0
    assert summary.loc["T1", "Enrollments"] == 2


def test_kpis_count_distinct_entities(data):
    summary = instructor_summary(data.teachers, data.integrated)
    kpis = calculate_kpis(summary, data.courses, data.transactions)
    assert kpis["total_instructors"] == 2
    assert kpis["total_courses"] == 3
    assert kpis["total_enrollments"] == 3
    assert kpis["average_course_rating"] == 4.0


def test_conflicting_primary_keys_are_rejected(data):
    teachers = data.teachers.copy()
    teachers.loc[1, "TeacherID"] = "T1"
    with pytest.raises(ValueError, match="conflicting duplicate TeacherID"):
        prepare_data(teachers, data.courses, data.transactions)


def test_workbook_loader_integrates_sheets_and_reports_invalid_links(data):
    transactions = pd.concat(
        [data.transactions, pd.DataFrame([{"TransactionID": "X4", "CourseID": "missing", "TeacherID": "T1"}])],
        ignore_index=True,
    )
    workbook_bytes = io.BytesIO()
    with pd.ExcelWriter(workbook_bytes, engine="openpyxl") as writer:
        data.teachers.to_excel(writer, sheet_name="Teachers", index=False)
        data.courses.to_excel(writer, sheet_name="Courses", index=False)
        transactions.to_excel(writer, sheet_name="Transactions", index=False)
    workbook_bytes.seek(0)

    loaded = load_workbook(workbook_bytes)

    assert len(loaded.integrated) == 3
    assert loaded.quality_report["transactions"]["rows_with_invalid_foreign_keys_removed"] == 1


def test_identical_ratings_do_not_create_a_high_tier():
    summary = pd.DataFrame({"TeacherRating": [4.5, 4.5, 4.5]})
    assert rating_tiers(summary).tolist() == ["Medium", "Medium", "Medium"]