# -*- coding: utf-8 -*-
# Copyright (C) Alex Urban (2019)
#
# This file is part of the GW DetChar python package.
#
# GW DetChar is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# GW DetChar is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with gwdetchar.  If not, see <http://www.gnu.org/licenses/>.

"""Tests for `gwdetchar.scattering`
"""

from copy import deepcopy

import pytest
import numpy
from numpy import testing as nptest

from gwpy.timeseries import TimeSeries
from gwpy.testing.utils import assert_segmentlist_equal

from .. import core

__author__ = 'Alex Urban <alexander.urban@ligo.org>'
__credits__ = 'Siddharth Soni <siddharth.soni@ligo.org>'


# global test objects

TWOPI = 2*numpy.pi
TIMES = numpy.arange(0, 32, 1./2048)
OPTIC = TimeSeries(
    numpy.cos(TWOPI*10*TIMES), sample_rate=2048, name='X1:TEST')


# -- make sure plots run end-to-end -------------------------------------------

def test_get_fringe_frequency():
    # calculate the fringe frequency
    fringef = core.get_fringe_frequency(OPTIC, multiplier=1)
    assert str(fringef.unit) == 'Hz'
    assert fringef.sample_rate.value == OPTIC.sample_rate.value
    assert fringef.size == OPTIC.size
    nptest.assert_almost_equal(
        fringef.value.max() * (1.064 / 2) / TWOPI, 10, decimal=2)


def test_get_blrms():
    # calculate the whitened, band-limited RMS
    fringef = core.get_fringe_frequency(OPTIC, multiplier=1)
    wblrms = core.get_blrms(fringef, fhigh=20, whiten=False)
    nptest.assert_array_equal(  # BLRMS should be equivalent
        wblrms.value, fringef.bandpass(4, 20).rms(1).value)


def test_get_segments():
    # get segments from optic motion
    fringef = core.get_fringe_frequency(OPTIC, multiplier=1)
    dqflag = core.get_segments(fringef, 10)
    assert dqflag.name == fringef.name
    assert len(dqflag.active) == 640
    assert_segmentlist_equal(dqflag.known, [OPTIC.span])


def test_get_optic_motion_channels_h1():
    channels = core.get_optic_motion_channels('H1')

    for group, common_channels in core.OPTIC_MOTION_CHANNELS.items():
        assert set(common_channels).issubset(channels[group])

    for group, specific_channels in (
        core.IFO_SPECIFIC_CHANNELS['H1'].items()
    ):
        assert set(specific_channels).issubset(channels[group])


def test_get_optic_motion_channels_l1():
    channels = core.get_optic_motion_channels('L1')

    for group, common_channels in core.OPTIC_MOTION_CHANNELS.items():
        assert set(common_channels).issubset(channels[group])

    for group, specific_channels in (
        core.IFO_SPECIFIC_CHANNELS['L1'].items()
    ):
        assert set(specific_channels).issubset(channels[group])


def test_get_optic_motion_channels_isolation():
    l1 = core.get_optic_motion_channels('L1')
    h1 = core.get_optic_motion_channels('H1')

    assert 'SUS-BS_M2_WIT_P_DQ' in l1['BS']
    assert 'SUS-BS_M2_WIT_Y_DQ' in l1['BS']
    assert 'SUS-BS_M2_WIT_P_DQ' not in h1['BS']
    assert 'SUS-BS_M2_WIT_Y_DQ' not in h1['BS']


def test_get_optic_motion_channels_no_mutation():
    common_before = deepcopy(core.OPTIC_MOTION_CHANNELS)
    specific_before = deepcopy(core.IFO_SPECIFIC_CHANNELS)

    l1 = core.get_optic_motion_channels('L1')
    h1 = core.get_optic_motion_channels('H1')

    assert core.OPTIC_MOTION_CHANNELS == common_before
    assert core.IFO_SPECIFIC_CHANNELS == specific_before

    # Modify the returned configurations.
    l1['BS'].append('TEST-L1-CHANNEL')
    h1['BS'].append('TEST-H1-CHANNEL')

    # Verify that the original dictionaries remain unchanged.
    assert core.OPTIC_MOTION_CHANNELS == common_before
    assert core.IFO_SPECIFIC_CHANNELS == specific_before

    # Verify that subsequent calls return unmodified configurations.
    assert 'TEST-L1-CHANNEL' not in (
        core.get_optic_motion_channels('L1')['BS']
    )
    assert 'TEST-H1-CHANNEL' not in (
        core.get_optic_motion_channels('H1')['BS']
    )


def test_get_optic_motion_channels_deduplication(monkeypatch):
    monkeypatch.setitem(
        core.IFO_SPECIFIC_CHANNELS,
        'L1',
        {
            'BS': [
                'SUS-BS_M1_DAMP_L_IN1_DQ',
                'TEST-CHANNEL',
                'TEST-CHANNEL',
            ],
        },
    )

    channels = core.get_optic_motion_channels('L1')

    assert channels['BS'].count('SUS-BS_M1_DAMP_L_IN1_DQ') == 1
    assert channels['BS'].count('TEST-CHANNEL') == 1


def test_get_optic_motion_channels_invalid_ifo():
    with pytest.raises(ValueError):
        core.get_optic_motion_channels('X1')
