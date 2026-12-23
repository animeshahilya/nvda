# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Unit tests for pending braille region updates."""

import unittest

import braille
from braille.regions.focus import getFocusRegions
from braille.regions.textInfo import TextInfoRegion
from config.configFlags import TetherTo

from ..textProvider import BasicTextProvider


class TestPendingUpdate(unittest.TestCase):
	def setUp(self) -> None:
		self.addCleanup(braille.handler._regionsPendingUpdate.clear)
		self.addCleanup(braille.handler.mainBuffer.clear)

	def test_regionReplacedBeforeUpdate(self) -> None:
		"""A caret move followed by a new focus in the same core cycle must not raise. (#21349)"""
		handler = braille.handler
		self.addCleanup(handler.setTether, handler._tether)
		handler.setTether(TetherTo.FOCUS.value)
		old = BasicTextProvider(text="old", selection=(1, 1))
		region = TextInfoRegion(old)
		region.update()
		handler._doNewObject([region])
		handler.handleCaretMove(old)
		self.assertTrue(handler._regionsPendingUpdate)

		new = BasicTextProvider(text="new")
		handler._doNewObject(getFocusRegions(new))
		handler._handlePendingUpdate()
		self.assertFalse(handler._regionsPendingUpdate)
		self.assertIs(new, handler.mainBuffer.regions[-1].obj)
