# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""Quran text, translations and reciter list that ship with the add-on."""

import json
import os

_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

# key, label shown in settings, file name
TRANSLATIONS = (
	("en", "English: Abdullah Yusuf Ali", "tr_en.txt"),
	("hi", "Hindi: Suhel Farooq Khan and Saifur Rahman Nadwi", "tr_hi.txt"),
	("ur", "Urdu: Fateh Muhammad Jalandhry", "tr_ur.txt"),
)
TRANSLATION_FILES = {key: filename for key, _label, filename in TRANSLATIONS}
TRANSLATION_LABELS = {key: label for key, label, _filename in TRANSLATIONS}

DEFAULT_TRANSLATION = "en"
DEFAULT_RECITER = "Alafasy_128kbps"


class QuranData:
	"""Lazy reader for the data files.

	The text files hold one ayah per line as ``surah|ayah|text``.
	"""

	def __init__(self, dataDir=_DATA_DIR):
		self._dir = dataDir
		self._surahs = None
		self._arabic = None
		self._translations = {}
		self._reciters = None

	def _path(self, name):
		return os.path.join(self._dir, name)

	def available(self):
		return all(os.path.isfile(self._path(name)) for name in ("surahs.json", "quran_ar.txt"))

	def surahs(self):
		if self._surahs is None:
			with open(self._path("surahs.json"), encoding="utf-8") as f:
				self._surahs = json.load(f)
		return self._surahs

	def surah(self, number):
		return self.surahs()[number - 1]

	def _parse(self, filename):
		"""Read a text file into 114 lists of ayah strings."""
		result = [[] for _ in range(114)]
		path = self._path(filename)
		if not os.path.isfile(path):
			return result
		with open(path, encoding="utf-8") as f:
			for line in f:
				line = line.strip()
				if not line or line.startswith("#"):
					continue
				parts = line.split("|", 2)
				if len(parts) < 3:
					continue
				try:
					surah = int(parts[0])
					ayah = int(parts[1])
				except ValueError:
					continue
				if not 1 <= surah <= 114:
					continue
				ayahs = result[surah - 1]
				if ayah == len(ayahs) + 1:
					ayahs.append(parts[2].strip())
		return result

	@property
	def arabic(self):
		if self._arabic is None:
			self._arabic = self._parse("quran_ar.txt")
		return self._arabic

	def translation(self, key):
		if key not in self._translations:
			filename = TRANSLATION_FILES.get(key, TRANSLATION_FILES[DEFAULT_TRANSLATION])
			self._translations[key] = self._parse(filename)
		return self._translations[key]

	def reciters(self):
		"""List of (name, folder) pairs."""
		if self._reciters is None:
			items = []
			path = self._path("reciters.txt")
			if os.path.isfile(path):
				with open(path, encoding="utf-8") as f:
					for line in f:
						line = line.strip()
						if not line or "|" not in line:
							continue
						name, folder = line.split("|", 1)
						if name.strip() and folder.strip():
							items.append((name.strip(), folder.strip()))
			self._reciters = items
		return self._reciters

	def reciterFolder(self, folder):
		"""Return the folder for a reciter, falling back to the default."""
		folders = [item[1] for item in self.reciters()]
		if folder in folders:
			return folder
		return folders[0] if folders else DEFAULT_RECITER

	def search(self, query, translationKey, limit=300):
		"""Return (surah, ayah, text) for every ayah whose translation contains the query."""
		needle = query.strip().casefold()
		if not needle:
			return []
		results = []
		for index, ayahs in enumerate(self.translation(translationKey)):
			for position, text in enumerate(ayahs):
				if needle in text.casefold():
					results.append((index + 1, position + 1, text))
					if len(results) >= limit:
						return results
		return results


_data = QuranData()


def available():
	return _data.available()


def surahs():
	return _data.surahs()


def surah(number):
	return _data.surah(number)


def arabic(number):
	return _data.arabic[number - 1]


def translation(key):
	return _data.translation(key)


def translationLabel(key):
	return TRANSLATION_LABELS.get(key, TRANSLATION_LABELS[DEFAULT_TRANSLATION])


def reciters():
	return _data.reciters()


def reciterFolder(folder):
	return _data.reciterFolder(folder)


def search(query, key, limit=300):
	return _data.search(query, key, limit)
