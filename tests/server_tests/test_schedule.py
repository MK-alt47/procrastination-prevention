"""Server tests for schedule caps, class budgets, and validation atomicity."""

from Procrastination_Prevention.Schedule import create_daily_schedule
from anvil.tables import app_tables


def test_daily_schedule_never_exceeds_six_hours_and_respects_class_budgets():
  """The daily cap wins when class study budgets add up to more than six hours."""
  result = create_daily_schedule([
    {
      "class_name": "Cap Test Biology",
      "daily_hours": "4",
      "assignment_count": "2",
      "minutes_per_assignment": "120",
    },
    {
      "class_name": "Cap Test Chemistry",
      "daily_hours": "4",
      "assignment_count": "2",
      "minutes_per_assignment": "120",
    },
  ])

  assert result["ok"] is True
  assert result["planned_minutes"] == 360
  assert result["unscheduled_minutes"] == 120

  biology = next(iter(app_tables.classes.search(class_name="Cap Test Biology")))
  chemistry = next(iter(app_tables.classes.search(class_name="Cap Test Chemistry")))
  plan = biology["study_plan"]
  assert plan["planned_minutes"] == 360
  assert plan["daily_limit_minutes"] == 360

  biology_assignments = list(app_tables.assignments.search(class_record=biology))
  chemistry_assignments = list(app_tables.assignments.search(class_record=chemistry))
  assert sum(row["scheduled_minutes"] for row in biology_assignments) == 240
  assert sum(row["scheduled_minutes"] for row in chemistry_assignments) == 120
  assert sum(row["scheduled_minutes"] for row in biology_assignments + chemistry_assignments) <= 360


def test_assignments_fit_within_a_shorter_daily_study_budget():
  """Assignment time is also capped by the hours entered for its class."""
  result = create_daily_schedule([
    {
      "class_name": "Short Budget History",
      "daily_hours": "1.5",
      "assignment_count": "2",
      "minutes_per_assignment": "60",
    },
  ])

  assert result["ok"] is True
  assert result["planned_minutes"] == 90
  assert result["unscheduled_minutes"] == 30
  history = next(iter(app_tables.classes.search(class_name="Short Budget History")))
  assignments = list(app_tables.assignments.search(class_record=history))
  assert sum(row["scheduled_minutes"] for row in assignments) == 90
  assert sum(row["unscheduled_minutes"] for row in assignments) == 30


def test_zero_assignments_are_saved_without_assignment_rows():
  """A zero-assignment class is saved without creating assignment records."""
  result = create_daily_schedule([
    {
      "class_name": "Empty Workload Art",
      "daily_hours": "2",
      "assignment_count": "0",
      "minutes_per_assignment": "",
    },
  ])

  assert result["ok"] is True
  assert result["planned_minutes"] == 0
  assert result["unscheduled_minutes"] == 0
  assert "No assignments were entered." in result["summary"]
  art = next(iter(app_tables.classes.search(class_name="Empty Workload Art")))
  assert list(app_tables.assignments.search(class_record=art)) == []


def test_invalid_class_data_does_not_save_a_partial_plan():
  """Invalid input returns a message before any plan row is persisted."""
  plans_before = len(list(app_tables.study_plans.search()))

  result = create_daily_schedule([
    {
      "class_name": "",
      "daily_hours": "2",
      "assignment_count": "1",
      "minutes_per_assignment": "30",
    },
  ])

  assert result["ok"] is False
  assert "name for class 1" in result["message"]
  assert len(list(app_tables.study_plans.search())) == plans_before
