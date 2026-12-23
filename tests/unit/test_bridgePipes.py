# A part of NonVisual Desktop Access (NVDA)
# Copyright (C) 2026 NV Access Limited
# This file may be used under the terms of the GNU General Public License, version 2 or later, as modified by the NVDA license.
# For full terms and any additional permissions, see the NVDA license file: https://github.com/nvaccess/nvda/blob/master/copying.txt

"""Unit tests for the pipes used by the NVDA bridge."""

import gc
import os
import unittest
from unittest.mock import patch

import win32file
from _bridge.base import FilePipeStream


class TestFilePipeStream(unittest.TestCase):
	def _makeStream(self) -> tuple[FilePipeStream, int, int]:
		"""Create a stream which reads what it writes, and return it with its file descriptors."""
		readFd, writeFd = os.pipe()
		return FilePipeStream(os.fdopen(readFd, "rb"), os.fdopen(writeFd, "wb")), readFd, writeFd

	def test_readsAndWrites(self) -> None:
		stream, _, _ = self._makeStream()
		stream.write(b"test")
		self.assertTrue(stream.poll(1))
		self.assertEqual(b"test", stream.read(4))
		stream.close()

	def test_handlesAreClosedOnce(self) -> None:
		stream, readFd, writeFd = self._makeStream()
		with patch.object(win32file, "CloseHandle") as closeHandle:
			stream.close()
			closeHandle.assert_not_called()
		self.assertTrue(stream.closed)
		for fd in (readFd, writeFd):
			with self.assertRaises(OSError):
				os.fstat(fd)
		# These get the descriptors which were just freed, so closing the stream's files again would close these.
		newFds = os.pipe()
		self.assertEqual({readFd, writeFd}, set(newFds))
		stream.close()
		del stream
		gc.collect()
		for fd in newFds:
			os.fstat(fd)
			os.close(fd)

	def test_readingAfterCloseRaisesEOFError(self) -> None:
		stream, _, _ = self._makeStream()
		stream.close()
		with self.assertRaises(EOFError):
			stream.read(1)
		with self.assertRaises(EOFError):
			stream.write(b"test")
		with self.assertRaises(EOFError):
			stream.poll(0)
