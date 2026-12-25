"""
GradeMate Business Services Package.
Calculation engines, grading schemes, academic planners, and report exports.
"""

from app.services.analytics_service import generate_analytics_data
from app.services.export_service import generate_csv_report
from app.services.gpa_service import calculate_cgpa, calculate_sgpa
from app.services.grading_service import (
    AVAILABLE_SCALES,
    UGC_10_SCALE,
    US_4_SCALE,
    get_grade_options,
    get_grade_point,
    get_grading_scale,
    get_scale_max,
)
from app.services.planner_service import calculate_required_sgpa
from app.services.reward_service import (
    get_or_create_milestone_progress,
    get_rewards_dashboard_data,
    process_task_toggle,
)

__all__ = [
    "generate_analytics_data",
    "calculate_sgpa",
    "calculate_cgpa",
    "calculate_required_sgpa",
    "generate_csv_report",
    "get_grading_scale",
    "get_scale_max",
    "get_grade_point",
    "get_grade_options",
    "AVAILABLE_SCALES",
    "UGC_10_SCALE",
    "US_4_SCALE",
    "process_task_toggle",
    "get_rewards_dashboard_data",
    "get_or_create_milestone_progress",
]
