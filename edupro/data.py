"""Workbook loading, validation, and integration for EduPro data."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import pandas as pd


REQUIRED_COLUMNS = {
    "teachers": {
        "TeacherID",
        "TeacherName",
        "Age",
        "Gender",
        "Expertise",
        "YearsOfExperience",
        "TeacherRating",
    },
    "courses": {"CourseID", "CourseName", "CourseCategory", "CourseLevel", "CourseRating"},
    "transactions": {"TransactionID", "CourseID", "TeacherID"},
}


@dataclass
class EduProData:
    teachers: pd.DataFrame
    courses: pd.DataFrame
    transactions: pd.DataFrame
    integrated: pd.DataFrame
    quality_report: dict[str, Any]


def _normalize_id(value: Any) -> Any:
    if pd.isna(value):
        return pd.NA
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _prepare_table(name: str, frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    frame = frame.copy()
    frame.columns = [str(column).strip() for column in frame.columns]
    original_rows = len(frame)
    missing_columns = REQUIRED_COLUMNS[name] - set(frame.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"The {name} sheet is missing required columns: {missing}")

    exact_duplicates = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().copy()

    id_column = {"teachers": "TeacherID", "courses": "CourseID", "transactions": "TransactionID"}[name]
    missing_ids = int(frame[id_column].isna().sum())
    frame = frame.loc[frame[id_column].notna()].copy()
    frame[id_column] = frame[id_column].map(_normalize_id).astype("string")
    if name == "transactions":
        for column in ("CourseID", "TeacherID"):
            frame[column] = frame[column].map(_normalize_id).astype("string")
    if frame[id_column].duplicated().any():
        duplicated = frame.loc[frame[id_column].duplicated(keep=False), id_column].unique().tolist()
        raise ValueError(f"The {name} sheet has conflicting duplicate {id_column} values: {duplicated[:5]}")

    numeric_columns = {
        "teachers": ("Age", "YearsOfExperience", "TeacherRating"),
        "courses": ("CourseRating",),
        "transactions": (),
    }[name]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    return frame, {
        "rows_loaded": int(original_rows),
        "exact_duplicate_rows_removed": exact_duplicates,
        "rows_missing_primary_id_removed": missing_ids,
    }


def prepare_data(
    teachers: pd.DataFrame, courses: pd.DataFrame, transactions: pd.DataFrame
) -> EduProData:
    """Validate three source tables and create a transaction-level integrated table."""
    teachers, teacher_report = _prepare_table("teachers", teachers)
    courses, course_report = _prepare_table("courses", courses)
    transactions, transaction_report = _prepare_table("transactions", transactions)

    for column in ("TeacherID",):
        teachers[column] = teachers[column].map(_normalize_id).astype("string")
    courses["CourseID"] = courses["CourseID"].map(_normalize_id).astype("string")

    invalid_teacher = ~transactions["TeacherID"].isin(teachers["TeacherID"])
    invalid_course = ~transactions["CourseID"].isin(courses["CourseID"])
    invalid_transactions = invalid_teacher | invalid_course
    transaction_report["rows_with_invalid_foreign_keys_removed"] = int(invalid_transactions.sum())
    transactions = transactions.loc[~invalid_transactions].copy()

    integrated = (
        transactions.merge(teachers, on="TeacherID", how="inner", validate="many_to_one")
        .merge(courses, on="CourseID", how="inner", validate="many_to_one")
    )
    return EduProData(
        teachers=teachers,
        courses=courses,
        transactions=transactions,
        integrated=integrated,
        quality_report={
            "teachers": teacher_report,
            "courses": course_report,
            "transactions": transaction_report,
            "missing_teacher_ratings": int(teachers["TeacherRating"].isna().sum()),
            "missing_course_ratings": int(courses["CourseRating"].isna().sum()),
            "integrated_enrollment_rows": int(len(integrated)),
        },
    )


def load_workbook(source: str | Path | IO[bytes]) -> EduProData:
    """Load Teachers, Courses, and Transactions worksheets from an Excel workbook."""
    try:
        workbook = pd.ExcelFile(source, engine="openpyxl")
    except Exception as exc:
        raise ValueError(f"Could not open the Excel workbook: {exc}") from exc

    sheet_lookup = {sheet.strip().casefold(): sheet for sheet in workbook.sheet_names}
    expected_sheets = ("teachers", "courses", "transactions")
    missing_sheets = [name for name in expected_sheets if name not in sheet_lookup]
    if missing_sheets:
        raise ValueError(f"Workbook is missing required sheets: {', '.join(missing_sheets)}")

    tables = {
        name: pd.read_excel(workbook, sheet_name=sheet_lookup[name], engine="openpyxl")
        for name in expected_sheets
    }
    return prepare_data(tables["teachers"], tables["courses"], tables["transactions"])


def save_integrated_csv(data: EduProData, destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    data.integrated.to_csv(path, index=False)
    return path