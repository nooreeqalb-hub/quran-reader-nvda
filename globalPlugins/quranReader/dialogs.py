# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""The surah list, the settings window and the search box.

Every window here is shown modeless, and reports what was chosen through a
callback. That is not a style choice. A script runs inside NVDA's core pump,
and a modal dialog keeps the script running until it closes, so the pump cannot
empty NVDA's event queue while the dialog is up. NVDA then goes silent the
moment the dialog appears and speaks again only after it closes. A modeless
dialog returns at once, the pump keeps running, and NVDA reads the window and
answers every arrow key while it is open.
"""

import addonHandler
import wx

addonHandler.initTranslation()


class _ModelessDialog(wx.Dialog):
	"""A dialog that closes itself and hands the result to a callback.

	``_result`` returns what the dialog found when OK is pressed, or None when
	it was cancelled or closed.
	"""

	def __init__(self, parent, title):
		super().__init__(parent, title=title)
		self._callback = None
		self._finished = False
		self.Bind(wx.EVT_BUTTON, self._onOk, id=wx.ID_OK)
		self.Bind(wx.EVT_BUTTON, self._onCancel, id=wx.ID_CANCEL)
		self.Bind(wx.EVT_CLOSE, self._onCancel)
		# A modeless window gets no Escape key of its own: wx only turns Escape
		# into Cancel for a dialog it is running modally. Without this the window
		# cannot be closed from the keyboard at all.
		self.bindEscape(self)

	def bindEscape(self, widget):
		"""Close on Escape, wherever the focus is inside the window."""
		widget.Bind(wx.EVT_CHAR_HOOK, self._onCharHook)

	def _onCharHook(self, event):
		if event.GetKeyCode() == wx.WXK_ESCAPE:
			self._onCancel(event)
			return
		event.Skip()

	def _result(self):
		return None

	def _onOk(self, event):
		self._finish(self._result())

	def _onCancel(self, event):
		self._finish(None)

	def _finish(self, result):
		if self._finished:
			return
		self._finished = True
		callback = self._callback
		self.Destroy()
		if callback is not None:
			# Leave the dialog's own event before anything is opened from it.
			wx.CallAfter(callback, result)


class SurahListDialog(_ModelessDialog):
	"""The list of the 114 surahs, with a Continue line when there is a bookmark."""

	def __init__(self, parent, surahs, bookmark=None, onChoose=None):
		super().__init__(parent, _("Quran reader"))
		self._callback = onChoose
		self._entries = []

		mainSizer = wx.BoxSizer(wx.VERTICAL)
		mainSizer.Add(
			wx.StaticText(self, label=_("Choose a surah")),
			border=10,
			flag=wx.ALL,
		)
		self.listBox = wx.ListBox(self, style=wx.LB_SINGLE)
		mainSizer.Add(self.listBox, proportion=1, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=10)
		mainSizer.Add(
			self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL),
			flag=wx.EXPAND | wx.ALL,
			border=10,
		)
		self.SetSizer(mainSizer)
		self.SetSize((540, 520))
		self.CentreOnScreen()

		# The whole list is built here, before the window is shown, so nothing
		# is filled in or read while it is open.
		if bookmark and 1 <= bookmark[0] <= len(surahs):
			surahNumber, ayah = bookmark
			meta = surahs[surahNumber - 1]
			self._add(
				"%s: %s, %s %s" % (_("Continue"), meta["name"], _("ayah"), ayah),
				(surahNumber, ayah),
			)
		for meta in surahs:
			self._add(
				"%s. %s, %s, %s %s"
				% (meta["n"], meta["name"], meta["meaning"], meta["ayahs"], _("ayahs")),
				(meta["n"], 1),
			)

		self.listBox.SetSelection(0)
		self.listBox.Bind(wx.EVT_LISTBOX_DCLICK, self._onOk)
		self.bindEscape(self.listBox)
		self.listBox.SetFocus()

	def _add(self, text, value):
		self.listBox.Append(text)
		self._entries.append(value)

	def _result(self):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND:
			return None
		return self._entries[index]


class SettingsDialog(_ModelessDialog):
	"""Translation and reciter."""

	def __init__(
		self,
		parent,
		translations,
		reciters,
		translationKey,
		reciterFolder,
		onSave=None,
	):
		super().__init__(parent, _("Quran reader settings"))
		self._callback = onSave
		self._translationKeys = [key for key, _label in translations]
		self._reciterFolders = [folder for _name, folder in reciters]

		mainSizer = wx.BoxSizer(wx.VERTICAL)
		grid = wx.FlexGridSizer(cols=2, vgap=10, hgap=10)
		grid.AddGrowableCol(1)

		grid.Add(wx.StaticText(self, label=_("Translation")), flag=wx.ALIGN_CENTER_VERTICAL)
		self.translationChoice = wx.Choice(self, choices=[label for _key, label in translations])
		if translationKey in self._translationKeys:
			self.translationChoice.SetSelection(self._translationKeys.index(translationKey))
		elif self._translationKeys:
			self.translationChoice.SetSelection(0)
		grid.Add(self.translationChoice, flag=wx.EXPAND)

		grid.Add(wx.StaticText(self, label=_("Reciter")), flag=wx.ALIGN_CENTER_VERTICAL)
		self.reciterChoice = wx.Choice(self, choices=[name for name, _folder in reciters])
		if reciterFolder in self._reciterFolders:
			self.reciterChoice.SetSelection(self._reciterFolders.index(reciterFolder))
		elif self._reciterFolders:
			self.reciterChoice.SetSelection(0)
		grid.Add(self.reciterChoice, flag=wx.EXPAND)

		mainSizer.Add(grid, proportion=1, flag=wx.EXPAND | wx.ALL, border=15)
		mainSizer.Add(
			self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL),
			flag=wx.EXPAND | wx.ALL,
			border=15,
		)
		self.SetSizer(mainSizer)
		self.SetSize((520, 240))
		self.CentreOnScreen()
		self.bindEscape(self.translationChoice)
		self.bindEscape(self.reciterChoice)
		self.translationChoice.SetFocus()

	def _result(self):
		translationKey = None
		translationIndex = self.translationChoice.GetSelection()
		if translationIndex != wx.NOT_FOUND and translationIndex < len(self._translationKeys):
			translationKey = self._translationKeys[translationIndex]
		reciterFolder = None
		reciterIndex = self.reciterChoice.GetSelection()
		if reciterIndex != wx.NOT_FOUND and reciterIndex < len(self._reciterFolders):
			reciterFolder = self._reciterFolders[reciterIndex]
		return (translationKey, reciterFolder)


class AskTextDialog(_ModelessDialog):
	"""One line of text, for the translation search."""

	def __init__(self, parent, title, label, onSubmit=None):
		super().__init__(parent, title)
		self._callback = onSubmit

		mainSizer = wx.BoxSizer(wx.VERTICAL)
		mainSizer.Add(wx.StaticText(self, label=label), border=10, flag=wx.ALL)
		self.textCtrl = wx.TextCtrl(self)
		mainSizer.Add(self.textCtrl, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=10)
		mainSizer.Add(
			self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL),
			flag=wx.EXPAND | wx.ALL,
			border=10,
		)
		self.SetSizer(mainSizer)
		self.SetSize((520, 200))
		self.CentreOnScreen()
		self.textCtrl.Bind(wx.EVT_TEXT_ENTER, self._onOk)
		self.bindEscape(self.textCtrl)
		self.textCtrl.SetFocus()

	def _result(self):
		return self.textCtrl.GetValue().strip()
