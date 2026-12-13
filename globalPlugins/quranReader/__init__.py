# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""Quran reader: read the Quran in NVDA, ayah by ayah, with recitation."""

import os
import re

import addonHandler
import api
import globalPluginHandler
import gui
import textInfos
import ui
import wx
from logHandler import log
from scriptHandler import script

addonHandler.initTranslation()

from . import audio, data, dialogs, pages, settings

_AYAH_HEADING = re.compile(r"^Ayah\s+(\d+)$")

# Rosh's own words, approved for the About page and the readme. Kept in English on purpose.
TANZIL_NOTICE = (
	"Quran text copyright 2007-2026 Tanzil Project, CC BY 3.0, copied verbatim. "
	"See tanzil.net for the text and its terms."
)

WHY_LINE = (
	"Made by Rosh Rehman, who is memorizing the Quran herself. "
	"No screen reader let her read, listen and follow along in Hindi, Urdu and English - "
	"so she built this addon, and made it free for everyone."
)


def _nvdaVersion():
	for moduleName in ("versionInfo", "buildVersion"):
		try:
			module = __import__(moduleName)
			return getattr(module, "version", "") or ""
		except Exception:
			continue
	return ""


def _version():
	try:
		return addonHandler.getCodeAddon().manifest["version"]
	except Exception:
		return "0.1.2"


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self):
		super().__init__()
		self._currentSurah = None
		self._dialog = None
		self._surahDialog = None
		self._settingsDialog = None
		self._askDialog = None
		self._menu = None
		self._menuItem = None
		self._menuItems = []
		self._player = None
		self._buildMenu()

	@property
	def player(self):
		"""The audio player, created the first time it is really needed.

		Nothing is opened, downloaded or loaded at NVDA startup.
		"""
		if self._player is None:
			self._player = audio.AyahPlayer(onError=self._onAudioError)
		return self._player

	def terminate(self):
		for name in ("_surahDialog", "_settingsDialog", "_askDialog"):
			dialog = getattr(self, name, None)
			setattr(self, name, None)
			if dialog is not None:
				try:
					dialog.Destroy()
				except Exception:
					log.debug("Could not close the Quran reader dialog", exc_info=True)
		try:
			gui.mainFrame.sysTrayIcon.toolsMenu.Remove(self._menuItem)
			self._menu.Destroy()
		except Exception:
			log.debug("Could not remove the Quran reader menu", exc_info=True)
		if self._player is not None:
			try:
				self._player.terminate()
			except Exception:
				log.debug("Could not stop the Quran reader audio", exc_info=True)
			self._player = None
		super().terminate()

	# Dialogs

	def _showDialog(self, dialog):
		"""Show one of our windows without stopping NVDA.

		A script runs inside NVDA's core pump, and the pump does not run again
		until the script returns. A modal dialog would keep the script busy for
		as long as it is open, so NVDA could not empty its event queue, could not
		speak the window and could not answer an arrow key: it looks frozen
		until the dialog closes. NVDA shows its own windows modeless for the
		same reason. The dialog reports its result through a callback, and
		NVDA's own helper puts the main frame in order around it.
		"""
		dialog.CentreOnScreen()
		gui.mainFrame.prePopup()
		try:
			dialog.Show()
		finally:
			gui.mainFrame.postPopup()

	# Menu

	def _buildMenu(self):
		self._menu = wx.Menu()
		entries = (
			(_("&Open Quran reader\tNVDA+Alt+Q"), self._onOpen),
			(_("&Continue reading"), self._onContinue),
			(_("&Search"), self._onSearch),
			(_("S&ettings"), self._onSettings),
			(_("&Audio test"), self._onAudioTest),
			(_("A&bout"), self._onAbout),
		)
		for label, handler in entries:
			item = self._menu.Append(wx.ID_ANY, label)
			gui.mainFrame.sysTrayIcon.Bind(wx.EVT_MENU, handler, item)
			self._menuItems.append(item)
		self._menuItem = gui.mainFrame.sysTrayIcon.toolsMenu.AppendSubMenu(self._menu, _("Quran reader"))

	def _onOpen(self, event):
		self.openSurahList()

	def _onContinue(self, event):
		bookmark = settings.bookmark()
		if not bookmark or not 1 <= bookmark[0] <= 114:
			ui.message(_("No bookmark yet. Play an ayah and the add-on remembers it."))
			return
		self.openSurah(bookmark[0], bookmark[1])

	def _onSearch(self, event):
		self._askText(
			_("Search the translation"),
			_("Word or phrase"),
			self._runSearch,
		)

	def _runSearch(self, query):
		self._askDialog = None
		query = (query or "").strip()
		if not query:
			return
		translationKey = settings.translation()
		ui.message(_("Searching. Please wait."))
		results = data.search(query, translationKey)
		if not results:
			ui.message(_("Nothing found"))
			return
		links = pages.htmlDialogClass() is not None
		body = pages.searchBody(
			query,
			results,
			lambda number: data.surah(number)["name"],
			data.translationLabel(translationKey),
			links=links,
		)
		actions = {}
		for surahNumber, ayah, _text in results:
			actions["%s%s-%s" % (pages.OPEN_ACTION, surahNumber, ayah)] = self._openHandler(surahNumber, ayah)
		self._showPage(body, _("Search: {query}").format(query=query), actions)

	def _onSettings(self, event):
		translations = [(key, label) for key, label, _file in data.TRANSLATIONS]
		dialog = dialogs.SettingsDialog(
			None,
			translations,
			data.reciters(),
			settings.translation(),
			settings.reciter(),
			onSave=self._saveSettings,
		)
		self._settingsDialog = dialog
		self._showDialog(dialog)

	def _saveSettings(self, result):
		self._settingsDialog = None
		if result is None:
			return
		translationKey, reciterFolder = result
		if translationKey is not None:
			settings.setValue("translation", translationKey)
		if reciterFolder is not None:
			settings.setValue("reciter", reciterFolder)
		ui.message(_("Settings saved"))

	def _onAudioTest(self, event):
		folder = data.reciterFolder(settings.reciter())
		if audio.isCached(folder, "001001.mp3"):
			ui.message(_("Audio test: Al-Fatihah, ayah 1"))
		else:
			ui.message(_("Audio test. Downloading Al-Fatihah, ayah 1. Please wait."))
		self.player.play(audio.ayahUrl(folder, 1, 1), "001001.mp3", folder)

	def _onAbout(self, event):
		backend = self._player.backendName if self._player is not None else None
		backend = backend or _("not used yet")
		links = pages.htmlDialogClass() is not None
		pageMode = _("links, Enter plays the ayah") if links else _("browse mode")
		body = "\n".join(
			[
				"<h1>%s</h1>" % pages.escape(_("Quran reader")),
				"<p>%s %s</p>" % (pages.escape(_("Version")), pages.escape(_version())),
				"<p>%s: %s</p>" % (pages.escape(_("NVDA version")), pages.escape(_nvdaVersion())),
				"<p>%s: %s</p>" % (pages.escape(_("Surah page")), pages.escape(pageMode)),
				"<h3>%s</h3>" % pages.escape(_("Sources")),
				"<p>%s: <a href=\"https://tanzil.net\">Tanzil (tanzil.net)</a></p>"
				% pages.escape(_("Arabic text")),
				"<p>%s</p>" % pages.escape(_(TANZIL_NOTICE)),
				"<p>%s: EveryAyah.com</p>" % pages.escape(_("Recitations")),
				"<p>%s: Abdullah Yusuf Ali</p>" % pages.escape(_("English translation")),
				"<p>%s: Suhel Farooq Khan and Saifur Rahman Nadwi</p>"
				% pages.escape(_("Hindi translation")),
				"<p>%s: Fateh Muhammad Jalandhry</p>" % pages.escape(_("Urdu translation")),
				"<h3>%s</h3>" % pages.escape(_("Audio")),
				"<p>%s: %s</p>" % (pages.escape(_("Back end")), pages.escape(backend)),
				"<p>%s</p>" % pages.escape(WHY_LINE),
				"<h3>%s</h3>" % pages.escape(_("Contact")),
				pages.contactLines(links),
			],
		)
		actions = {}
		if links:
			actions[pages.CONTACT_EMAIL_ACTION] = self._openEmail
		self._showPage(body, _("About the Quran reader"), actions)

	# Reading

	def openSurahList(self):
		if not data.available():
			ui.message(_("The Quran text files are missing from the add-on."))
			return
		existing = self._surahDialog
		if existing is not None:
			try:
				existing.Raise()
				existing.listBox.SetFocus()
				return
			except Exception:
				log.debug("Could not raise the open surah list", exc_info=True)
				self._surahDialog = None
		# The surah list and the bookmark are read here, before the window
		# appears, so the window only ever has to draw what it was given.
		surahs = data.surahs()
		bookmark = settings.bookmark()
		dialog = dialogs.SurahListDialog(
			None,
			surahs,
			bookmark=bookmark,
			onChoose=self._onSurahChosen,
		)
		self._surahDialog = dialog
		self._showDialog(dialog)

	def _onSurahChosen(self, selection):
		self._surahDialog = None
		if selection:
			self.openSurah(selection[0], selection[1])

	def openSurah(self, surahNumber, startAyah=1):
		meta = data.surah(surahNumber)
		arabicAyahs = data.arabic(surahNumber)
		translationKey = settings.translation()
		translationAyahs = data.translation(translationKey)[surahNumber - 1]
		try:
			startAyah = max(1, min(int(startAyah), len(arabicAyahs)))
		except (TypeError, ValueError):
			startAyah = 1
		links = pages.htmlDialogClass() is not None
		if len(arabicAyahs) > 60:
			ui.message(_("Building the page. Please wait."))
		body = pages.surahBody(
			meta,
			arabicAyahs,
			translationAyahs,
			data.translationLabel(translationKey),
			start=startAyah,
			links=links,
		)
		actions = {}
		for ayah in range(startAyah, len(arabicAyahs) + 1):
			actions["%s%s" % (pages.PLAY_ACTION, ayah)] = self._playHandler(surahNumber, ayah)
		actions[pages.START_ACTION] = self._openHandler(surahNumber, 1)
		self._currentSurah = surahNumber
		self._showPage(body, "%s. %s" % (meta["n"], meta["name"]), actions)

	def _playHandler(self, surahNumber, ayah):
		def handler():
			self._play(surahNumber, ayah)

		return handler

	def _openHandler(self, surahNumber, ayah):
		def handler():
			self.openSurah(surahNumber, ayah)

		return handler

	def _showPage(self, body, title, actions):
		dialogClass = pages.htmlDialogClass()
		if dialogClass is not None:
			dialog = None
			try:
				dialog = dialogClass(None, pages.wrapDocument(body, title), title, buttons=None)
				for name, handler in actions.items():
					dialog.registerAction(name, handler)
				self._dialog = dialog
				gui.mainFrame.prePopup()
				try:
					dialog.Show()
				finally:
					gui.mainFrame.postPopup()
				return
			except Exception:
				log.error("Could not open the HTML page, using browse mode", exc_info=True)
				self._dialog = None
				if dialog is not None:
					try:
						dialog.Destroy()
					except Exception:
						log.debug("Could not close the failed page", exc_info=True)
		ui.browseableMessage(body, title, isHtml=True)
		ui.message(_("NVDA+Alt+Enter plays the ayah at the cursor."))

	# Playback

	def _play(self, surahNumber, ayah):
		folder = data.reciterFolder(settings.reciter())
		key = "%03d%03d.mp3" % (surahNumber, ayah)
		self._currentSurah = surahNumber
		settings.setBookmark(surahNumber, ayah)
		name = data.surah(surahNumber)["name"]
		if audio.isCached(folder, key):
			ui.message(_("Playing {surah}, ayah {ayah}").format(surah=name, ayah=ayah))
		else:
			ui.message(
				_("Downloading {surah}, ayah {ayah}. Please wait.").format(surah=name, ayah=ayah),
			)
		self.player.play(audio.ayahUrl(folder, surahNumber, ayah), key, folder)

	def _playAtCursor(self):
		if self._currentSurah is None:
			ui.message(_("Open a surah first."))
			return
		ayah = self._ayahAtCursor()
		if ayah is None:
			ui.message(_("Put the cursor on an ayah heading first."))
			return
		self._play(self._currentSurah, ayah)

	def _ayahAtCursor(self):
		try:
			focus = api.getFocusObject()
			treeInterceptor = getattr(focus, "treeInterceptor", None)
			if treeInterceptor is None:
				return None
			info = treeInterceptor.makeTextInfo(textInfos.POSITION_CARET)
			info.collapse()
			for _attempt in range(8):
				candidate = info.copy()
				candidate.expand(textInfos.UNIT_PARAGRAPH)
				match = _AYAH_HEADING.match(candidate.text.strip())
				if match:
					return int(match.group(1))
				if info.move(textInfos.UNIT_PARAGRAPH, -1) == 0:
					break
				info.collapse()
		except Exception:
			log.debug("Could not find the ayah at the cursor", exc_info=True)
		return None

	def _openEmail(self):
		address = "mailto:%s" % pages.CONTACT_EMAIL
		try:
			os.startfile(address)
		except Exception:
			log.debug("Could not open the mail client", exc_info=True)
			try:
				wx.LaunchDefaultBrowser(address)
			except Exception:
				log.error("Could not open the mail client", exc_info=True)

	def _onAudioError(self, message):
		ui.message(message)

	# Helpers

	def _askText(self, title, label, callback):
		dialog = dialogs.AskTextDialog(None, title, label, onSubmit=callback)
		self._askDialog = dialog
		self._showDialog(dialog)

	# Scripts

	@script(
		description=_("Open the Quran reader"),
		category=_("Quran reader"),
		gesture="kb:NVDA+alt+q",
	)
	def script_openReader(self, gesture):
		self.openSurahList()

	@script(
		description=_("Play the ayah at the cursor"),
		category=_("Quran reader"),
		gesture="kb:NVDA+alt+enter",
	)
	def script_playAyah(self, gesture):
		self._playAtCursor()

	@script(
		description=_("Stop the recitation"),
		category=_("Quran reader"),
		gesture="kb:NVDA+alt+s",
	)
	def script_stopRecitation(self, gesture):
		if self._player is not None:
			self._player.stop()
		ui.message(_("Stopped"))
