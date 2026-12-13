# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""The surah list and the settings dialogs."""

import addonHandler
import wx

addonHandler.initTranslation()


class SurahListDialog(wx.Dialog):
	def __init__(self, parent, surahs, bookmark=None):
		super().__init__(parent, title=_("Quran reader"))
		self.selection = None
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
		self.Bind(wx.EVT_BUTTON, self._onOk, id=wx.ID_OK)
		self.listBox.Bind(wx.EVT_LISTBOX_DCLICK, self._onChoose)
		self.listBox.SetFocus()

	def _add(self, text, value):
		self.listBox.Append(text)
		self._entries.append(value)

	def _onOk(self, event):
		self._onChoose(event)

	def _onChoose(self, event):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND:
			self.EndModal(wx.ID_CANCEL)
			return
		self.selection = self._entries[index]
		self.EndModal(wx.ID_OK)


class SettingsDialog(wx.Dialog):
	def __init__(self, parent, translations, reciters, translationKey, reciterFolder):
		super().__init__(parent, title=_("Quran reader settings"))
		self.translationKey = translationKey
		self.reciterFolder = reciterFolder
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
		self.Bind(wx.EVT_BUTTON, self._onOk, id=wx.ID_OK)
		self.translationChoice.SetFocus()

	def _onOk(self, event):
		translationIndex = self.translationChoice.GetSelection()
		if translationIndex != wx.NOT_FOUND and translationIndex < len(self._translationKeys):
			self.translationKey = self._translationKeys[translationIndex]
		reciterIndex = self.reciterChoice.GetSelection()
		if reciterIndex != wx.NOT_FOUND and reciterIndex < len(self._reciterFolders):
			self.reciterFolder = self._reciterFolders[reciterIndex]
		self.EndModal(wx.ID_OK)
