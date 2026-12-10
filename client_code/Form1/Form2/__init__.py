"""Collect class workloads, request a plan, and open the plan results form."""

from ._anvil_designer import Form2Template
from anvil import *
import anvil.server


class Form2(Form2Template):
  def __init__(self, **properties):
    """Initialize the workload form from its generated Anvil template."""
    super().__init__(**properties)

  @handle("build_classes_button", "click")
  def build_classes_button_click(self, **event_args):
    # Validate the requested number of repeated class-entry rows.
    try:
      class_count = int(self.class_count_box.text)
    except (TypeError, ValueError):
      self.status_label.text = "Enter a whole number of classes."
      return

    if class_count < 1 or class_count > 20:
      self.status_label.text = "Enter between 1 and 20 classes."
      return

    # Give each class its own bound item in the RepeatingPanel.
    self.classes_panel.items = [
      {
        "class_name": "Class {}".format(index + 1),
        "daily_hours": "",
        "assignment_count": "",
        "minutes_per_assignment": "",
      }
      for index in range(class_count)
    ]
    self.status_label.text = "Enter each class's daily study hours and assignment estimates."

  @handle("create_schedule_button", "click")
  def create_schedule_button_click(self, **event_args):
    # Don't submit an empty RepeatingPanel if the user skipped building class fields.
    class_items = list(self.classes_panel.items)
    if len(class_items) == 0:
      self.status_label.text = "Enter the number of classes and build the class fields first."
      return

    # no duplicate submissions while the server validates and saves the plan.
    self.create_schedule_button.enabled = False
    try:
      result = anvil.server.call("create_daily_schedule", class_items)
    finally:
      self.create_schedule_button.enabled = True

    # Keep validation  on this form when the server returns an error from the user.
    if not result["ok"]:
      self.status_label.text = result["message"]
      return

    # Show successful output on its own form and pass only the display summary.
    open_form(
      "Procrastination_Prevention.Form1.ScheduleResult",
      summary=result["summary"],
    )

  @handle("class_count_box", "pressed_enter")
  def class_count_box_pressed_enter(self, **event_args):
    """Reserved handler for Enter in the class-count box; no action is assigned."""
    pass
