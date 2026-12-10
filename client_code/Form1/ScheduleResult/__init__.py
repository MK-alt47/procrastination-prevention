"""Display the summary returned after a daily plan is saved successfully."""

from ._anvil_designer import ScheduleResultTemplate
from anvil import *


class ScheduleResult(ScheduleResultTemplate):
  def __init__(self, summary="", **properties):
    """Accept the server-generated summary and place it in the display label."""
    super().__init__(**properties)
    self.summary_label.text = summary
