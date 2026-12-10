"""Welcome page that routes the user into the schedule questionnaire."""

from ._anvil_designer import Form1Template
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class Form1(Form1Template):
  def __init__(self, **properties):
    """Initialize the welcome form using its generated Anvil template."""
    super().__init__(**properties)

  # The welcome page's main button starts the schedule intake flow.
  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    open_form("Procrastination_Prevention.Form1.Form2")
    #Above snippet takes the user to the new form
