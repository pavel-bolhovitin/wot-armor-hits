"""FieldsModel: a view model of plain fields, an item of a list of the page."""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel


class FieldsModel(ViewModel):
    """A view model of the fields of FIELDS: ((name, default), ...) in order, as the page reads
    them. The default's type is the field's: a flag (bool), a whole number (int), a
    number (float) or a text."""

    FIELDS = ()

    def __init__(self):
        super(FieldsModel, self).__init__(properties=len(self.FIELDS))

    def set_fields(self, fields):
        """Set the fields: {name: value}."""
        names = [name for name, _ in self.FIELDS]
        for name, value in fields.items():
            index = names.index(name)
            default = self.FIELDS[index][1]
            if isinstance(default, bool):
                self._setBool(index, value)
            elif isinstance(default, int):
                self._setNumber(index, value)
            elif isinstance(default, float):
                self._setReal(index, value)
            else:
                self._setString(index, value)

    def _initialize(self):
        super(FieldsModel, self)._initialize()
        for name, default in self.FIELDS:
            if isinstance(default, bool):
                self._addBoolProperty(name, default)
            elif isinstance(default, int):
                self._addNumberProperty(name, default)
            elif isinstance(default, float):
                self._addRealProperty(name, default)
            else:
                self._addStringProperty(name, default)
