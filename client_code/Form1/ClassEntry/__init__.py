from ._anvil_designer import ClassEntryTemplate
from anvil import *


class ClassEntry(ClassEntryTemplate):
  def __init__(self, **properties):
    super().__init__(**properties)
