# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""Ayah recitation: download the MP3, then play it.

Two back ends are tried in order. The Windows MCI interface needs nothing but
the standard library and plays MP3 without opening a window. If MCI cannot play
the file, wx.media is used, which NVDA's wxPython build ships.
"""

import ctypes
import os
import tempfile
import threading

import addonHandler
import ui
import wx
from logHandler import log

addonHandler.initTranslation()

EVERYAYAH_URL = "https://everyayah.com/data/{folder}/{key}.mp3"
CACHE_FOLDER_NAME = "nvda-quran-reader"


class AudioError(Exception):
	pass


def ayahUrl(folder, surah, ayah):
	return EVERYAYAH_URL.format(folder=folder, key="%03d%03d" % (surah, ayah))


def isCached(folder, key):
	"""True when this ayah is already on disk, so playing it needs no download."""
	path = os.path.join(cacheDir(), folder, key)
	try:
		return os.path.isfile(path) and os.path.getsize(path) > 0
	except OSError:
		return False


def cacheDir():
	path = os.path.join(tempfile.gettempdir(), CACHE_FOLDER_NAME)
	try:
		os.makedirs(path, exist_ok=True)
	except OSError:
		log.warning("Could not create the audio cache folder", exc_info=True)
	return path


class _MciBackend:
	"""Plays MP3 through the Windows MCI interface."""

	name = "Windows MCI"

	def __init__(self):
		self._winmm = ctypes.WinDLL("winmm")
		self._winmm.mciSendStringW.argtypes = [
			ctypes.c_wchar_p,
			ctypes.c_wchar_p,
			ctypes.c_uint,
			ctypes.c_void_p,
		]
		self._winmm.mciSendStringW.restype = ctypes.c_uint
		self._winmm.mciGetErrorStringW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_uint]
		self._winmm.mciGetErrorStringW.restype = ctypes.c_int
		self._alias = "quranreader"

	def _send(self, command):
		buffer = ctypes.create_unicode_buffer(512)
		code = self._winmm.mciSendStringW(command, buffer, 512, None)
		return code, buffer.value

	def _errorText(self, code):
		buffer = ctypes.create_unicode_buffer(512)
		self._winmm.mciGetErrorStringW(code, buffer, 512)
		return buffer.value or "MCI error %s" % code

	def play(self, path):
		self.stop()
		code, _text = self._send('open "%s" type mpegvideo alias %s' % (path, self._alias))
		if code != 0:
			raise AudioError(self._errorText(code))
		code, _text = self._send("play %s" % self._alias)
		if code != 0:
			error = self._errorText(code)
			self.stop()
			raise AudioError(error)

	def isPlaying(self):
		code, value = self._send("status %s mode" % self._alias)
		return code == 0 and value.strip() == "playing"

	def stop(self):
		self._send("stop %s" % self._alias)
		self._send("close %s" % self._alias)

	def destroy(self):
		self.stop()


class _WxMediaBackend:
	"""Plays MP3 with wx.media, which needs a window to attach to."""

	name = "wx.media"

	def __init__(self):
		import wx.media

		self._media = wx.media
		self._frame = wx.Frame(None, title="Quran reader")
		self._frame.Hide()
		self._control = wx.media.MediaCtrl(self._frame, style=wx.media.MEDIACTRLPLAYERCONTROLS_NONE)
		self._control.Bind(wx.media.EVT_MEDIA_LOADED, self._onLoaded)

	def _onLoaded(self, event):
		try:
			self._control.Play()
		except Exception:
			log.error("Could not start the wx.media playback", exc_info=True)

	def play(self, path):
		self.stop()
		if not self._control.Load(path):
			raise AudioError("wx.media could not load the file")

	def isPlaying(self):
		try:
			return self._control.GetState() == self._media.MEDIASTATE_PLAYING
		except Exception:
			return False

	def stop(self):
		try:
			self._control.Stop()
		except Exception:
			pass

	def destroy(self):
		try:
			self._frame.Destroy()
		except Exception:
			pass


class AyahPlayer:
	def __init__(self, onError=None):
		self._onError = onError
		self._backends = None
		self._backend = None
		self._token = 0
		self.backendName = None

	def _candidates(self):
		if self._backends is None:
			backends = []
			for factory in (_MciBackend, _WxMediaBackend):
				try:
					backends.append(factory())
				except Exception:
					log.debug("Audio back end %s is not available", factory.__name__, exc_info=True)
			self._backends = backends
		return self._backends

	def play(self, url, key, folder):
		self._token += 1
		token = self._token
		self.stop()
		folderPath = os.path.join(cacheDir(), folder)
		try:
			os.makedirs(folderPath, exist_ok=True)
		except OSError:
			log.warning("Could not create the recitation cache folder", exc_info=True)
		path = os.path.join(folderPath, key)
		if os.path.isfile(path) and os.path.getsize(path) > 0:
			self._startPlayback(path, token)
			return
		threading.Thread(target=self._download, args=(url, path, token), daemon=True).start()

	def _download(self, url, path, token):
		# Imported here rather than at the top of the module, so that loading the
		# add-on at NVDA startup does not pull in the network stack.
		import urllib.request

		temporary = path + ".part"
		try:
			request = urllib.request.Request(url, headers={"User-Agent": "NVDA-QuranReader/0.1"})
			with urllib.request.urlopen(request, timeout=30) as response, open(temporary, "wb") as output:
				output.write(response.read())
			os.replace(temporary, path)
		except Exception:
			log.warning("Could not download %s", url, exc_info=True)
			try:
				os.remove(temporary)
			except OSError:
				pass
			wx.CallAfter(
				self._fail,
				token,
				_("The recitation could not be downloaded. Check the internet connection."),
			)
			return
		wx.CallAfter(self._startPlayback, path, token)

	def _startPlayback(self, path, token):
		if token != self._token:
			return
		errors = []
		for backend in self._candidates():
			try:
				backend.play(path)
			except Exception as error:
				errors.append("%s: %s" % (backend.name, error))
				continue
			self._backend = backend
			self.backendName = backend.name
			return
		self._fail(
			token,
			_("No audio could be played. Tried: {tried}").format(tried="; ".join(errors) or _("nothing")),
		)

	def _fail(self, token, message):
		if token != self._token:
			return
		log.warning("Quran reader audio: %s", message)
		if self._onError is not None:
			self._onError(message)
		else:
			ui.message(message)

	def stop(self):
		if self._backend is not None:
			try:
				self._backend.stop()
			except Exception:
				log.debug("Could not stop the recitation", exc_info=True)

	def terminate(self):
		for backend in self._backends or []:
			try:
				backend.destroy()
			except Exception:
				log.debug("Could not destroy an audio back end", exc_info=True)
		self._backends = []
		self._backend = None
