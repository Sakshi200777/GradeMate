"""
Academic Export Service (Credit-Free Percentage-Based Method).
Generates structured CSV files for complete academic records, single semesters,
and side-by-side semester comparisons using Actual Marks Percentage and Estimated SGPA/CGPA.
"""

import csv
from datetime import datetime
import io
from typing import Any

from app.services.gpa_service import (
    ESTIMATED_DISCLAIMER,
    calculate_cgpa,
    extract_semester_marks,
)


def generate_csv_report(user: Any, semesters: list[Any]) -> str:
    """
    Generates CSV report for the student's entire academic history using
    Actual Marks Percentage and Estimated SGPA/CGPA (no credits or credit points).
    """
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["GRADEMATE - COMPLETE ACADEMIC PERFORMANCE REPORT"])
    writer.writerow(["Student Name", getattr(user, "full_name", "Student")])
    writer.writerow(["Email", getattr(user, "email", "")])
    writer.writerow(["University Roll No.", getattr(user, "student_id", None) or "Not Provided"])
    writer.writerow(["Course & Branch", f"{getattr(user, 'course', 'B.Tech')} - {getattr(user, 'branch', '')}"])
    writer.writerow(["Institution", getattr(user, "university_name", "Gurugram University")])
    writer.writerow(["Generated Date", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow(["Note", ESTIMATED_DISCLAIMER])
    writer.writerow([])

    writer.writerow([
        "Semester #",
        "Academic Term",
        "Course Code",
        "Course Name",
        "Marks Obtained",
        "Maximum Marks",
        "Actual Marks %",
        "Grade Letter",
        "Result Status",
    ])

    sorted_semesters = sorted(semesters or [], key=lambda s: getattr(s, "semester_number", 0))

    for sem in sorted_semesters:
        term_label = getattr(sem, "academic_term", None) or f"Semester {sem.semester_number}"
        sem_obt, sem_max, sem_pct, sem_sgpa = extract_semester_marks(sem)

        for sub in getattr(sem, "subjects", []):
            raw_marks = getattr(sub, "marks_obtained", None)
            marks_str = f"{float(raw_marks):.1f}" if raw_marks is not None else "Not Available"
            raw_max = getattr(sub, "max_marks", None)
            max_str = f"{float(raw_max):.0f}" if raw_max is not None else "100"

            pct_str = "Not Available"
            if raw_marks is not None and raw_max and float(raw_max) > 0:
                pct_str = f"{(float(raw_marks) / float(raw_max) * 100):.2f}%"

            is_pass = getattr(sub, "is_pass", True)
            status_str = "Passed" if is_pass else "Reappear / Fail"

            writer.writerow([
                sem.semester_number,
                term_label,
                getattr(sub, "course_code", "") or "-",
                getattr(sub, "course_name", "Subject"),
                marks_str,
                max_str,
                pct_str,
                getattr(sub, "grade_letter", "P"),
                status_str,
            ])

        writer.writerow([
            f"Semester {sem.semester_number} Totals",
            term_label,
            "",
            "",
            f"{float(sem_obt):.1f}",
            f"{float(sem_max):.0f}",
            f"{float(sem_pct):.2f}%",
            "",
            f"SGPA: {float(sem_sgpa):.2f} / 10",
        ])
        writer.writerow([])

    cgpa_data = calculate_cgpa(sorted_semesters)
    writer.writerow(["CUMULATIVE ESTIMATED PERFORMANCE SUMMARY"])
    writer.writerow(["Total Semesters Recorded", cgpa_data.get("semesters_count", 0)])
    writer.writerow(["Total Obtained Marks", f"{float(cgpa_data.get('cumulative_marks_obtained', 0)):.1f}"])
    writer.writerow(["Total Maximum Marks", f"{float(cgpa_data.get('cumulative_max_marks', 0)):.0f}"])
    writer.writerow(["Actual Marks Percentage", f"{float(cgpa_data.get('cumulative_marks_percentage', 0)):.2f}%"])
    writer.writerow(["Estimated CGPA", f"{float(cgpa_data.get('cgpa', 0)):.2f} / 10"])

    return output.getvalue()


def generate_semester_csv(user: Any, semester: Any) -> str:
    """Generates a downloadable CSV performance statement for a single specific semester."""
    output = io.StringIO()
    writer = csv.writer(output)

    term_label = getattr(semester, "academic_term", None) or f"Semester {semester.semester_number}"
    sem_obt, sem_max, sem_pct, sem_sgpa = extract_semester_marks(semester)

    writer.writerow(["GRADEMATE - SEMESTER PERFORMANCE STATEMENT"])
    writer.writerow(["Student Name", getattr(user, "full_name", "Student")])
    writer.writerow(["Roll Number", getattr(user, "student_id", None) or "Not Provided"])
    writer.writerow(["Semester", f"Semester {semester.semester_number} ({term_label})"])
    writer.writerow(["Estimated SGPA", f"{float(sem_sgpa):.2f} / 10.0"])
    writer.writerow(["Total Marks", f"{float(sem_obt):.1f} / {float(sem_max):.0f}"])
    writer.writerow(["Actual Marks Percentage", f"{float(sem_pct):.2f}%"])
    writer.writerow(["Note", ESTIMATED_DISCLAIMER])
    writer.writerow(["Date Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])

    writer.writerow([
        "Course Code",
        "Course Name",
        "Marks Obtained",
        "Maximum Marks",
        "Actual Marks %",
        "Grade Letter",
        "Status",
    ])

    for sub in getattr(semester, "subjects", []):
        raw_marks = getattr(sub, "marks_obtained", None)
        marks_str = f"{float(raw_marks):.1f}" if raw_marks is not None else "Not Available"
        raw_max = getattr(sub, "max_marks", None)
        max_str = f"{float(raw_max):.0f}" if raw_max is not None else "100"

        pct_str = "Not Available"
        if raw_marks is not None and raw_max and float(raw_max) > 0:
            pct_str = f"{(float(raw_marks) / float(raw_max) * 100):.2f}%"

        is_pass = getattr(sub, "is_pass", True)

        writer.writerow([
            getattr(sub, "course_code", "") or "-",
            getattr(sub, "course_name", "Subject"),
            marks_str,
            max_str,
            pct_str,
            getattr(sub, "grade_letter", "P"),
            "Passed" if is_pass else "Reappear / Backlog",
        ])

    return output.getvalue()


def generate_comparison_csv(user: Any, sem1: Any, sem2: Any) -> str:
    """Generates a structured side-by-side CSV comparison of two semesters."""
    output = io.StringIO()
    writer = csv.writer(output)

    term1 = getattr(sem1, "academic_term", None) or f"Semester {sem1.semester_number}"
    term2 = getattr(sem2, "academic_term", None) or f"Semester {sem2.semester_number}"

    writer.writerow(["GRADEMATE - SEMESTER COMPARATIVE PERFORMANCE ANALYSIS"])
    writer.writerow(["Student Name", getattr(user, "full_name", "Student")])
    writer.writerow(["Email", getattr(user, "email", "")])
    writer.writerow(["Comparison", f"Semester {sem1.semester_number} ({term1}) VS Semester {sem2.semester_number} ({term2})"])
    writer.writerow(["Note", ESTIMATED_DISCLAIMER])
    writer.writerow(["Date Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])

    m1, mx1, pct1_dec, sgpa1_dec = extract_semester_marks(sem1)
    m2, mx2, pct2_dec, sgpa2_dec = extract_semester_marks(sem2)
    sgpa1, sgpa2 = float(sgpa1_dec), float(sgpa2_dec)
    sgpa_diff = round(sgpa2 - sgpa1, 2)
    marks1, marks2 = float(m1), float(m2)
    marks_diff = round(marks2 - marks1, 2)
    max1, max2 = float(mx1), float(mx2)
    pct1, pct2 = float(pct1_dec), float(pct2_dec)
    pct_diff = round(pct2 - pct1, 2)

    subs1 = len(getattr(sem1, "subjects", []))
    subs2 = len(getattr(sem2, "subjects", []))
    passed1 = getattr(sem1, "passed_count", 0) or 0
    passed2 = getattr(sem2, "passed_count", 0) or 0
    failed1 = getattr(sem1, "failed_count", 0) or 0
    failed2 = getattr(sem2, "failed_count", 0) or 0

    writer.writerow(["Metric", f"Semester {sem1.semester_number}", f"Semester {sem2.semester_number}", "Difference (Sem 2 - Sem 1)", "Trend"])
    writer.writerow(["Estimated SGPA", f"{sgpa1:.2f}", f"{sgpa2:.2f}", f"{sgpa_diff:+.2f}", "Improved" if sgpa_diff > 0 else "Declined" if sgpa_diff < 0 else "Neutral"])
    writer.writerow(["Marks Obtained", f"{marks1:.1f}", f"{marks2:.1f}", f"{marks_diff:+.1f}", "Improved" if marks_diff > 0 else "Declined" if marks_diff < 0 else "Neutral"])
    writer.writerow(["Maximum Marks", f"{max1:.0f}", f"{max2:.0f}", f"{(max2 - max1):+.0f}", "—"])
    writer.writerow(["Actual Marks Percentage", f"{pct1:.2f}%", f"{pct2:.2f}%", f"{pct_diff:+.2f}%", "Improved" if pct_diff > 0 else "Declined" if pct_diff < 0 else "Neutral"])
    writer.writerow(["Total Subjects", subs1, subs2, subs2 - subs1, "—"])
    writer.writerow(["Passed Subjects", passed1, passed2, passed2 - passed1, "—"])
    writer.writerow(["Failed Subjects", failed1, failed2, failed2 - failed1, "—"])
    writer.writerow([])

    verdict = (
        f"Semester {sem2.semester_number} outperformed Semester {sem1.semester_number} with a {sgpa_diff:+.2f} higher Estimated SGPA."
        if sgpa_diff > 0
        else f"Semester {sem1.semester_number} outperformed Semester {sem2.semester_number} with a {abs(sgpa_diff):.2f} higher Estimated SGPA."
        if sgpa_diff < 0
        else f"Both Semester {sem1.semester_number} and Semester {sem2.semester_number} achieved identical Estimated SGPA ({sgpa1:.2f})."
    )
    writer.writerow(["PERFORMANCE VERDICT", verdict])

    return output.getvalue()
