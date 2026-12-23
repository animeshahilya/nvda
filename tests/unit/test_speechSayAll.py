# A part of NonVisual Desktop Access (NVDA)
# This file is covered by the GNU General Public License.
# See the file COPYING for more details.
# Copyright (C) 2026 NV Access Limited

"""Unit tests for say all."""

import unittest
from unittest.mock import Mock, patch

from speech import sayAll
from treeInterceptorHandler import TreeInterceptor


class TestReader(unittest.TestCase):
	@patch("speech.sayAll.systemUtils.preventSystemIdle")
	@patch.object(sayAll._CaretTextReader, "getInitialTextInfo", side_effect=NotImplementedError)
	def test_failedConstructionDoesNotPreventSystemIdle(
		self,
		getInitialTextInfo: Mock,
		preventSystemIdle: Mock,
	) -> None:
		with self.assertRaises(NotImplementedError):
			sayAll._CaretTextReader(Mock())

		preventSystemIdle.assert_not_called()


class TestDocumentClosed(unittest.TestCase):
	def test_lineReachedAfterDocumentClosed(self) -> None:
		"""If a web page goes away while it is being read, say all must stop cleanly instead of raising an error."""

		class ClosedDocument(TreeInterceptor):
			isReady = False

			def makeTextInfo(self, position):
				raise OSError("The document no longer exists")

		reader = object.__new__(sayAll._CaretTextReader)
		reader.reader = Mock()
		reader.trigger = trigger = Mock()
		reader.numBufferedLines = 0
		reader._systemIdlePreventionActive = False
		with patch("speech.sayAll.systemUtils.resetThreadExecutionState"):
			reader.lineReached(ClosedDocument(Mock()), Mock(), Mock())
		self.assertIsNone(reader.reader)
		trigger.exit.assert_called_once()
