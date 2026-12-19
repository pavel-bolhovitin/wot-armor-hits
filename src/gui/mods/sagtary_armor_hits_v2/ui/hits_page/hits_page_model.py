"""HitsPageModel: the page's view model, a view model of each component in it."""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel

from .battle_selector import BattleSelectorModel


class HitsPageModel(ViewModel):
    """window.model of the page: model.battleSelector."""

    def __init__(self):
        super(HitsPageModel, self).__init__(properties=1)

    @property
    def battle_selector(self):
        """The battle selector's view model."""
        return self._getViewModel(0)

    def _initialize(self):
        super(HitsPageModel, self)._initialize()
        self._addViewModelProperty('battleSelector', BattleSelectorModel())
