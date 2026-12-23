# A part of NonVisual Desktop Access (NVDA)
# This file is covered by the GNU General Public License.
# See the file COPYING for more details.
# Copyright (C) 2026 NV Access Limited

"""Unit tests for say all."""

import gc
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import queueHandler
import speech
import textInfos
from speech import sayAll
from speech.commands import CallbackCommand
from speech.extensions import post_speechPaused
from treeInterceptorHandler import TreeInterceptor

from .textProvider import BasicTextProvider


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


class TestPausedSpeech(unittest.TestCase):
	"""Say all must survive speech being paused and resumed. (#10946)"""

	def setUp(self) -> None:
		self.state = SimpleNamespace(isPaused=False)
		self.spoken: list[str] = []
		self.callbacks: list[CallbackCommand] = []
		self.handler = sayAll._SayAllHandler(
			sayAll.SpeechWithoutPauses(speakFunc=self._speak),
			Mock(),
			lambda info, **kwargs: [[info.text]],
			Mock(),
		)
		for target, name, value in (
			(speech.speech, "getState", lambda: self.state),
			(speech.speech, "cancelSpeech", self._cancelSpeech),
			(sayAll, "SayAllHandler", self.handler),
			(sayAll, "SayAllProfileTrigger", Mock()),
			(sayAll.systemUtils, "preventSystemIdle", Mock()),
			(sayAll.systemUtils, "resetThreadExecutionState", Mock()),
			(sayAll._CaretTextReader, "updateCaret", Mock()),
		):
			patcher = patch.object(target, name, value)
			patcher.start()
			self.addCleanup(patcher.stop)
		self._clearQueue()
		self.addCleanup(self._clearQueue)

	def _clearQueue(self) -> None:
		while not queueHandler.eventQueue.empty():
			queueHandler.eventQueue.get_nowait()

	def _cancelSpeech(self) -> None:
		self.handler.stop()
		self.callbacks.clear()
		self.state.isPaused = False

	def _speak(self, sequence: list) -> None:
		"""Like speech.speak: speaking while speech is paused cancels the paused speech first."""
		if self.state.isPaused:
			self._cancelSpeech()
		self.spoken.extend(item.strip() for item in sequence if isinstance(item, str))
		self.callbacks.extend(item for item in sequence if isinstance(item, CallbackCommand))

	def _pause(self, switch: bool) -> None:
		"""Like speech.pauseSpeech."""
		post_speechPaused.notify(switch=switch)
		self.state.isPaused = switch

	def _reachNextCallback(self) -> None:
		self.callbacks.pop(0).run()

	def _start(self) -> None:
		obj = BasicTextProvider(text="One.\nTwo.\nThree.\n")
		with patch.object(
			sayAll._CaretTextReader,
			"getInitialTextInfo",
			lambda reader: obj.makeTextInfo(textInfos.POSITION_FIRST),
		):
			self.handler.readText(sayAll.CURSOR.CARET, startedFromScript=True)

	def test_lineReachedWhilePausedContinuesOnResume(self) -> None:
		self._start()
		self._pause(True)
		self._reachNextCallback()
		self.assertEqual(["One."], self.spoken)
		gc.collect()
		self.assertTrue(self.handler.isRunning())

		self._pause(False)
		queueHandler.flushQueue(queueHandler.eventQueue)
		self.assertEqual(["One.", "Two."], self.spoken)
		self._reachNextCallback()
		self.assertEqual(["One.", "Two.", "Three."], self.spoken)

	def test_stoppingWhilePausedDoesNotContinueOnResume(self) -> None:
		self._start()
		self._pause(True)
		self._reachNextCallback()
		self.handler.stop()
		gc.collect()
		self.assertFalse(self.handler.isRunning())

		self._pause(False)
		queueHandler.flushQueue(queueHandler.eventQueue)
		self.assertEqual(["One."], self.spoken)

	def test_startingWhilePausedReadsPastFirstLine(self) -> None:
		"""For example, Shift is pressed in silence just before a web page is read automatically."""
		self._pause(True)
		self._start()
		self.assertFalse(self.state.isPaused)
		self._reachNextCallback()
		self.assertEqual(["One.", "Two."], self.spoken)

	def test_stoppedWhileSpeakingLine(self) -> None:
		with patch.object(self.handler.speechWithoutPausesInstance, "speak", lambda seq: self.handler.stop()):
			self._start()
		self.assertFalse(self.handler.isRunning())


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
