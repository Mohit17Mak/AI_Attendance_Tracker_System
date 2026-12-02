from types import SimpleNamespace
from unittest.mock import patch

from app.services.ai_engine import AIEngine


def test_performance_remark_thresholds():
    assert AIEngine.generate_performance_remark(85) == "Good"
    assert AIEngine.generate_performance_remark(75) == "Good"
    assert AIEngine.generate_performance_remark(60) == "Average"
    assert AIEngine.generate_performance_remark(50) == "Average"
    assert AIEngine.generate_performance_remark(42) == "Needs Improvement"


@patch("app.services.ai_engine._generate_gemini_advice", return_value=None)
def test_attendance_warning_fallback(_mock_gemini):
    ok = AIEngine.generate_attendance_warning(82.0)
    assert ok["has_warning"] is False
    assert ok["severity"] == "none"

    med = AIEngine.generate_attendance_warning(70.0)
    assert med["has_warning"] is True
    assert med["severity"] == "medium"

    high = AIEngine.generate_attendance_warning(55.0)
    assert high["has_warning"] is True
    assert high["severity"] == "high"


def test_validate_student_data():
    valid = AIEngine.validate_student_data("CS101", "Aarav Patel", 4)
    assert valid["is_valid"] is True
    assert valid["errors"] == []

    invalid = AIEngine.validate_student_data("", "12345", 10)
    assert invalid["is_valid"] is False
    assert len(invalid["errors"]) == 3


def test_calculate_required_attendance_exact_and_edge_cases():
    empty = AIEngine.calculate_required_attendance(0, 0)
    assert empty["lectures_needed"] == 0
    assert empty["achievable"] is True

    already = AIEngine.calculate_required_attendance(20, 16, target_percentage=75.0)
    assert already["lectures_needed"] == 0

    # 2/3 = 66.67%; attending 1 more -> 3/4 = 75.0%
    exact = AIEngine.calculate_required_attendance(3, 2, target_percentage=75.0)
    assert exact["lectures_needed"] == 1
    assert exact["achievable"] is True


@patch("app.services.ai_engine._generate_gemini_advice", return_value="Attend the next 5 classes consistently.")
def test_generate_student_insights_with_gemini(_mock_gemini):
    student = SimpleNamespace(
        name="Riya",
        semester=5,
        attendance=SimpleNamespace(attendance_percentage=68.0),
        average_marks=82.0,
    )
    insights = AIEngine.generate_student_insights(student)
    assert insights["attendance_status"] == "Fair"
    assert insights["performance_status"] == "Excellent"
    assert insights["overall_status"] == "Satisfactory"
    assert insights["recommendations"][0] == "Attend the next 5 classes consistently."
