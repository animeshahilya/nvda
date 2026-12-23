# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Tests for handling of menuStart win events."""

import unittest
from unittest.mock import patch

import eventHandler
import IAccessibleHandler
import NVDAObjects.IAccessible
import oleacc
from comInterfaces import IAccessible2Lib as IA2


class TestProcessMenuStart(unittest.TestCase):
	def _isFocusForcedToMenu(self, focusRole: int) -> bool:
		focus = object.__new__(NVDAObjects.IAccessible.IAccessible)
		focus.IAccessibleRole = focusRole
		menu = object.__new__(NVDAObjects.IAccessible.IAccessible)
		menu.IAccessibleRole = oleacc.ROLE_SYSTEM_MENUPOPUP
		menu.shouldAllowIAccessibleMenuStartEvent = True
		with (
			patch.object(eventHandler, "lastQueuedFocusObject", focus),
			patch.object(IAccessibleHandler, "winEventToNVDAEvent", return_value=("menuStart", menu)),
			patch.object(IAccessibleHandler, "processFocusNVDAEvent") as processFocus,
		):
			IAccessibleHandler.processMenuStartWinEvent(0, 0, 0, 0, True)
		return processFocus.called

	def test_focusStaysOnMenuItems(self):
		for role in (
			oleacc.ROLE_SYSTEM_MENUPOPUP,
			oleacc.ROLE_SYSTEM_MENUITEM,
			IA2.IA2_ROLE_CHECK_MENU_ITEM,
			IA2.IA2_ROLE_RADIO_MENU_ITEM,
		):
			with self.subTest(role=role):
				self.assertFalse(self._isFocusForcedToMenu(role))

	def test_focusMovesToMenuFromOtherControls(self):
		self.assertTrue(self._isFocusForcedToMenu(oleacc.ROLE_SYSTEM_PUSHBUTTON))
