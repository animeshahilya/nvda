# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Unit tests for the eventHandler module."""

import unittest

import eventHandler

from .objectProvider import PlaceholderNVDAObject


class _AppModule:
	def __init__(self):
		self.calls = 0

	def event_test(self, obj, nextHandler):
		self.calls += 1
		nextHandler()


class _Object(PlaceholderNVDAObject):
	sleepMode = False
	calls = 0


class TestExecuteEvent(unittest.TestCase):
	def test_typeErrorInHandler_notRunAgain(self):
		"""A TypeError raised inside a handler must not cause any handler in the chain to run twice."""

		class Obj(_Object):
			def event_test(self):
				self.calls += 1
				raise TypeError("Raised inside the handler")

		obj = Obj()
		obj.appModule = _AppModule()
		eventHandler.executeEvent("test", obj)
		self.assertEqual((obj.appModule.calls, obj.calls), (1, 1))

	def test_unsupportedArguments_stillRun(self):
		"""A handler which does not accept all of the arguments is still called with those it supports."""

		class Obj(_Object):
			def event_test(self):
				self.calls += 1

		obj = Obj()
		obj.appModule = None
		eventHandler.executeEvent("test", obj, extra=1)
		self.assertEqual(obj.calls, 1)
