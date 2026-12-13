# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""Settings and bookmark, stored as JSON in the NVDA user configuration folder."""

import json
import os

import globalVars
from logHandler import log

from . import data

_DEFAULTS = {
	"translation": data.DEFAULT_TRANSLATION,
	"reciter": data.DEFAULT_RECITER,
	"bookmark": None,
}

_settings = None


def _path():
	return os.path.join(globalVars.appArgs.configPath, "quranReader.json")


def load():
	global _settings
	if _settings is not None:
		return _settings
	values = dict(_DEFAULTS)
	try:
		with open(_path(), encoding="utf-8") as f:
			stored = json.load(f)
		if isinstance(stored, dict):
			for key in _DEFAULTS:
				if key in stored:
					values[key] = stored[key]
	except FileNotFoundError:
		pass
	except Exception:
		log.warning("Could not read the Quran reader settings", exc_info=True)
	_settings = values
	return _settings


def save():
	"""Write the settings file in one step, so a half written file is never left behind."""
	path = _path()
	temporary = path + ".tmp"
	try:
		with open(temporary, "w", encoding="utf-8") as f:
			json.dump(load(), f, ensure_ascii=False, indent=1)
		os.replace(temporary, path)
	except Exception:
		log.warning("Could not save the Quran reader settings", exc_info=True)
		try:
			os.remove(temporary)
		except OSError:
			pass


def get(key):
	return load().get(key, _DEFAULTS.get(key))


def setValue(key, value):
	values = load()
	if values.get(key) == value:
		return
	values[key] = value
	save()


def translation():
	return get("translation")


def reciter():
	return get("reciter")


def bookmark():
	value = get("bookmark")
	if isinstance(value, (list, tuple)) and len(value) == 2:
		try:
			return int(value[0]), int(value[1])
		except (TypeError, ValueError):
			return None
	return None


def setBookmark(surah, ayah):
	setValue("bookmark", [int(surah), int(ayah)])
