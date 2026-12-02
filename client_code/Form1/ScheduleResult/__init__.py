from ._anvil_designer import ScheduleResultTemplate
from anvil import *


class ScheduleResult(ScheduleResultTemplate):
  def __init__(self, summary="", **properties):
    super().__init__(**properties)
    self.summary_label.text = summary
