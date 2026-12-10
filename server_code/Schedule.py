from datetime import datetime, timezone
import math
from typing import TypedDict

import anvil.server
import anvil.tables
from anvil.tables import app_tables


# Keep the planner's total scheduled work at or below six hours per day.
MAX_DAILY_MINUTES = 360
# Bound form generation and server-side processing for one plan.
MAX_CLASSES = 20
MAX_ASSIGNMENTS_PER_PLAN = 200
# Accept up to one full day as the estimate for a single assignment.
MAX_MINUTES_PER_ASSIGNMENT = 1440


class NormalizedClass(TypedDict):
  """Validated class inputs in the units and shape used by the planner."""
  name: str
  hours: float
  daily_minutes: int
  assignment_count: int
  minutes_per_assignment: int
  class_order: int


def _parse_whole_number(value):
  """Return an integer for whole-number input, or None when it is invalid."""
  # bool is an int subclass in Python, but it is not a valid numeric answer here.
  if isinstance(value, bool):
    return None
  if isinstance(value, float) and not value.is_integer():
    return None
  try:
    return int(value)
  except (TypeError, ValueError):
    return None


def _format_duration(minutes):
  """Format a minute count as a short human-readable duration."""
  hours, remaining_minutes = divmod(minutes, 60)
  if hours and remaining_minutes:
    return "{} hr {} min".format(hours, remaining_minutes)
  if hours:
    return "{} hr".format(hours)
  return "{} min".format(remaining_minutes)


@anvil.server.callable
@anvil.tables.in_transaction
def create_daily_schedule(class_inputs: list[dict[str, object]]) -> dict[str, object]:
  """Validate a submitted workload, save it, and return its daily plan summary."""
  # Reject an invalid class list before creating any Data Table rows.
  if not isinstance(class_inputs, list) or not 1 <= len(class_inputs) <= MAX_CLASSES:
    return {"ok": False, "message": "Add between 1 and 20 classes."}

  # Normalize every class first so user-correctable errors cannot save a partial plan.
  classes: list[NormalizedClass] = []
  total_assignment_count = 0

  for index, class_input in enumerate(class_inputs, start=1):
    if not isinstance(class_input, dict):
      return {"ok": False, "message": "Check the details entered for each class."}

    class_name = class_input.get("class_name")
    if not isinstance(class_name, str) or not class_name.strip():
      return {"ok": False, "message": "Enter a name for class {}.".format(index)}
    class_name = class_name.strip()
    if len(class_name) > 100:
      return {"ok": False, "message": "Keep each class name under 100 characters."}

    # Parse hours as a finite number and convert the value to a per-class minute budget.
    raw_hours = class_input.get("daily_hours")
    if isinstance(raw_hours, bool) or not isinstance(raw_hours, (str, int, float)):
      hours = math.nan
    else:
      try:
        hours = float(raw_hours)
      except (TypeError, ValueError):
        hours = math.nan
    if not math.isfinite(hours) or hours < 0 or hours > 24:
      return {
        "ok": False,
        "message": "Enter daily study hours from 0 to 24 for {}.".format(class_name),
      }

    # Validate each class's assignment count and per-assignment time estimate.
    assignment_count = _parse_whole_number(class_input.get("assignment_count"))
    if assignment_count is None or assignment_count < 0:
      return {
        "ok": False,
        "message": "Enter a whole number of assignments (0 or more) for {}.".format(class_name),
      }

    if assignment_count == 0:
      minutes_per_assignment = 0
    else:
      minutes_per_assignment = _parse_whole_number(class_input.get("minutes_per_assignment"))
      if (
        minutes_per_assignment is None
        or minutes_per_assignment < 1
        or minutes_per_assignment > MAX_MINUTES_PER_ASSIGNMENT
      ):
        return {
          "ok": False,
          "message": "Enter an estimate from 1 to 1440 minutes per assignment for {}.".format(class_name),
        }

    total_assignment_count += assignment_count
    classes.append({
      "name": class_name,
      "hours": hours,
      "daily_minutes": int(round(hours * 60)),
      "assignment_count": assignment_count,
      "minutes_per_assignment": minutes_per_assignment,
      "class_order": index,
    })

  # Reject plans that exceed the server-side assignment limit before persistence.
  if total_assignment_count > MAX_ASSIGNMENTS_PER_PLAN:
    return {
      "ok": False,
      "message": "This plan can include up to 200 assignments. Reduce the count and try again.",
    }

  # The usable budget is the lesser of six hours and the sum of entered class budgets.
  daily_budget = min(MAX_DAILY_MINUTES, sum(class_data["daily_minutes"] for class_data in classes))
  remaining_daily_minutes = daily_budget
  planned_minutes = 0
  unscheduled_minutes = 0
  schedule_lines = []
  unscheduled_by_class: dict[str, dict[str, int]] = {}

  # Persist a parent plan row; class rows link to it and assignment rows link to each class.
  # The plan totals are filled after assignment allocation finishes.
  plan_row = app_tables.study_plans.add_row(
    created_at=datetime.now(timezone.utc),
    number_of_classes=len(classes),
    daily_limit_minutes=MAX_DAILY_MINUTES,
    planned_minutes=0,
    unscheduled_minutes=0,
  )

  # Allocate work in the submitted class and assignment order until a budget is exhausted.
  for class_data in classes:
    class_row = app_tables.classes.add_row(
      study_plan=plan_row,
      class_name=class_data["name"],
      daily_study_hours=class_data["hours"],
      class_order=class_data["class_order"],
    )
    class_remaining_minutes = min(class_data["daily_minutes"], remaining_daily_minutes)

    for assignment_number in range(1, class_data["assignment_count"] + 1):
      estimated_minutes = class_data["minutes_per_assignment"]
      # An assignment can use only its estimate, its class budget, and the daily remainder.
      scheduled_minutes = min(estimated_minutes, class_remaining_minutes, remaining_daily_minutes)
      assignment_unscheduled_minutes = estimated_minutes - scheduled_minutes

      # Keep each original estimate alongside the scheduled and unscheduled portions.
      app_tables.assignments.add_row(
        class_record=class_row,
        assignment_number=assignment_number,
        estimated_minutes=estimated_minutes,
        scheduled_minutes=scheduled_minutes,
        unscheduled_minutes=assignment_unscheduled_minutes,
      )

      planned_minutes += scheduled_minutes
      unscheduled_minutes += assignment_unscheduled_minutes
      class_remaining_minutes -= scheduled_minutes
      remaining_daily_minutes -= scheduled_minutes

      # Include scheduled work in the display, noting any part left unscheduled.
      if scheduled_minutes:
        line = "{} — Assignment {}: {}".format(
          class_data["name"], assignment_number, _format_duration(scheduled_minutes)
        )
        if assignment_unscheduled_minutes:
          line += " scheduled; {} remains unscheduled".format(
            _format_duration(assignment_unscheduled_minutes)
          )
        schedule_lines.append(line)

      # Aggregate the remainder by class for the summary shown to the user.
      if assignment_unscheduled_minutes:
        entry = unscheduled_by_class.setdefault(class_data["name"], {"count": 0, "minutes": 0})
        entry["count"] += 1
        entry["minutes"] += assignment_unscheduled_minutes

  # Update the saved plan with the final totals after all assignments are allocated.
  plan_row["planned_minutes"] = planned_minutes
  plan_row["unscheduled_minutes"] = unscheduled_minutes

  # Build a multi-line summary for the separate results form.
  summary_lines = [
    "Daily plan: {} scheduled (maximum 6 hours).".format(_format_duration(planned_minutes))
  ]
  if total_assignment_count == 0:
    summary_lines.append("No assignments were entered.")
  elif schedule_lines:
    summary_lines.append("Scheduled work:")
    summary_lines.extend("• " + line for line in schedule_lines)
  else:
    summary_lines.append("No assignment work fits within the daily study hours entered.")

  if unscheduled_minutes:
    summary_lines.append("Unscheduled work: {} across {} assignment(s).".format(
      _format_duration(unscheduled_minutes),
      sum(entry["count"] for entry in unscheduled_by_class.values()),
    ))
    for class_name, entry in unscheduled_by_class.items():
      summary_lines.append("• {}: {} assignment(s), {}".format(
        class_name, entry["count"], _format_duration(entry["minutes"])
      ))
  elif total_assignment_count:
    summary_lines.append("All estimated assignment work fits in today's plan.")

  return {
    "ok": True,
    "planned_minutes": planned_minutes,
    "unscheduled_minutes": unscheduled_minutes,
    "summary": "\n".join(summary_lines),
  }
