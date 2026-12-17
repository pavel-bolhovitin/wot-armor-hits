"""Each recording makes the battle expected of it; --update-expected writes that battle again."""
from __future__ import absolute_import, division, print_function

import os

import pytest
from battle_recordings import (play, read_events, read_expected, recordings, write_events,
                               write_expected)
from fakes import whole_battle


@pytest.mark.parametrize('path', recordings(),
                         ids=[os.path.basename(path) for path in recordings()])
def test_a_recording_makes_the_expected_battle(path, request):
    battle = play(read_events(path))
    if request.config.getoption('--update-expected'):
        write_expected(path, battle)
    assert battle == read_expected(path)


def test_a_recording_written_and_read(tmpdir):
    path = str(tmpdir.join('battle'))
    write_events(path, whole_battle())
    assert read_events(path) == whole_battle()
    write_expected(path, play(whole_battle()))
    assert read_expected(path) == play(read_events(path))
