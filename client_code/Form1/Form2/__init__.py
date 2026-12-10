from ._anvil_designer import Form2Template
from anvil import *
import anvil.server


class Form2(Form2Template):
  def __init__(self, **properties):
    super().__init__(**properties)

  @handle("build_classes_button", "click")
  def build_classes_button_click(self, **event_args):
    try:
      class_count = int(self.class_count_box.text)
    except (TypeError, ValueError):
      self.status_label.text = "Enter a whole number of classes."
      return

    if class_count < 1 or class_count > 20:
      self.status_label.text = "Enter between 1 and 20 classes."
      return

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
    class_items = list(self.classes_panel.items)
    if len(class_items) == 0:
      self.status_label.text = "Enter the number of classes and build the class fields first."
      return

    self.create_schedule_button.enabled = False
    try:
      result = anvil.server.call("create_daily_schedule", class_items)
    finally:
      self.create_schedule_button.enabled = True

    if not result["ok"]:
      self.status_label.text = result["message"]
      return

    open_form(
      "Procrastination_Prevention.Form1.ScheduleResult",
      summary=result["summary"],
    )

  @handle("class_count_box", "pressed_enter")
  def class_count_box_pressed_enter(self, **event_args):
    """This method is called when the user presses Enter in this text box"""
    pass  # Write Code Here
