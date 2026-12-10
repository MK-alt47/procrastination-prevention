# This is all the imports required to form the template and componets needed for Anvil Specificaly. 
from ._anvil_designer import Form1Template
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class Form1(Form1Template):
  def __init__(self, **properties):
    super().__init__(**properties)

  # This button takes the user to the second form where they will complete the survey.
  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    open_form("Procrastination_Prevention.Form1.Form2")
