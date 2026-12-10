"""Shared page frame used by the welcome, intake, and results forms."""

from ._anvil_designer import BaseLayoutTemplate
from anvil import *
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class BaseLayout(BaseLayoutTemplate):
  def __init__(self, **properties):
    """Initialize the shared layout and its title, actions, and content slots."""
    super().__init__(**properties)
