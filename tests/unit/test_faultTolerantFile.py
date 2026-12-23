# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Unit tests for fileUtils.FaultTolerantFile."""

import os
import tempfile
import unittest
from unittest.mock import patch

from fileUtils import FaultTolerantFile


class TestFaultTolerantFile(unittest.TestCase):
	def setUp(self):
		directory = tempfile.TemporaryDirectory()
		self.addCleanup(directory.cleanup)
		self.directory = directory.name
		self.path = os.path.join(self.directory, "test.ini")
		with open(self.path, "wb") as f:
			f.write(b"old")

	def _assertOnlyFile(self, content: bytes):
		self.assertEqual(os.listdir(self.directory), ["test.ini"])
		with open(self.path, "rb") as f:
			self.assertEqual(f.read(), content)

	def test_success(self):
		with FaultTolerantFile(self.path) as f:
			f.write(b"new")
		self._assertOnlyFile(b"new")

	def test_errorWhileWriting(self):
		with self.assertRaises(ValueError), FaultTolerantFile(self.path) as f:
			f.write(b"new")
			raise ValueError
		self._assertOnlyFile(b"old")

	def test_errorWhileReplacing(self):
		with (
			patch("winKernel.moveFileEx", side_effect=PermissionError),
			self.assertRaises(PermissionError),
			FaultTolerantFile(self.path) as f,
		):
			f.write(b"new")
		self._assertOnlyFile(b"old")
