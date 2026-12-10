"""One repeated form for a class's daily study time and assignment estimates."""

from ._anvil_designer import ClassEntryTemplate
from anvil import *


class ClassEntry(ClassEntryTemplate):
  def __init__(self, **properties):
    """Initialize this item form; its fields bind directly to self.item."""
    super().__init__(**properties)
