# -*- coding: utf-8 -*-
# Quran reader for NVDA.
# Copyright (C) 2026 Rosh Rehman (Noor-e-Qalb).
# This file is covered by the GNU General Public License, version 2 or later.

"""HTML for the surah page and the search results page.

Each ayah is a heading followed by the Arabic text and the translation, so the
page can be read in browse mode and jumped through with heading navigation.

When NVDA offers an HTML message dialog that can call back into Python (NVDA
2026.3 and later), every ayah heading is a link and pressing Enter on it plays
that ayah. Otherwise the page has plain headings and playback is on the
NVDA+Alt+Enter shortcut.
"""

import html as _html

ACTION_PREFIX = "nvda-action://"
PLAY_ACTION = "play-"
OPEN_ACTION = "open-"
START_ACTION = "start"
CONTACT_EMAIL_ACTION = "contact-email"

# Rosh's contact details, as given. The link text is the readable address, the
# href is the exact destination.
CONTACT_EMAIL = "nooreeqalb@gmail.com"
CONTACT_YOUTUBE_URL = "https://www.youtube.com/@noor-ehidaayat97"
CONTACT_YOUTUBE_TEXT = "@noor-ehidaayat97"
CONTACT_WHATSAPP_URL = "https://wa.me/919354729460"
CONTACT_WHATSAPP_TEXT = "+91 93547 29460"
CONTACT_GITHUB_URL = "https://github.com/nooreeqalb-hub"
CONTACT_GITHUB_TEXT = "@nooreeqalb-hub"


def htmlDialogClass():
	"""Return NVDA's HTML message dialog class when this version has one."""
	try:
		from gui.message import HtmlMessageDialog
	except Exception:
		return None
	return HtmlMessageDialog


def escape(text):
	return _html.escape(text, quote=False)


def wrapDocument(body, title):
	return (
		'<!doctype html>\n<html><head><meta charset="utf-8">'
		'<meta http-equiv="X-UA-Compatible" content="IE=edge">'
		f"<title>{escape(title)}</title>"
		"<style>body{margin:1em;font-size:1.1em;line-height:1.5}"
		"h1{font-size:1.3em}h3{margin:1.2em 0 0.2em;font-size:1em}"
		"p{margin:0.2em 0}</style></head><body>"
		+ body
		+ "</body></html>"
	)


def surahBody(meta, arabicAyahs, translationAyahs, translationLabel, start=1, links=True):
	"""Build the page for one surah, beginning at ``start`` (1 based)."""
	parts = [f"<h1>{meta['n']}. {escape(meta['name'])}</h1>"]
	parts.append(
		f"<p>{escape(meta['meaning'])}, {escape(str(meta['ayahs']))} ayahs, "
		f"{escape(meta['revelation'])}, {escape(translationLabel)}</p>"
	)
	if start > 1:
		label = escape("Read from ayah 1")
		if links:
			parts.append(f'<p><a href="{ACTION_PREFIX}{START_ACTION}">{label}</a></p>')
		else:
			parts.append(f"<p>{label}</p>")
	for index in range(start - 1, len(arabicAyahs)):
		ayah = index + 1
		heading = f"Ayah {ayah}"
		if links:
			heading = f'<a href="{ACTION_PREFIX}{PLAY_ACTION}{ayah}">{heading}</a>'
		parts.append(f"<h3>{heading}</h3>")
		parts.append(f"<p>{escape(arabicAyahs[index])}</p>")
		text = translationAyahs[index] if index < len(translationAyahs) else ""
		parts.append(f"<p>{escape(text)}</p>")
	return "\n".join(parts)


def contactLines(links=True):
	"""The three contact lines: service name, then the address as the link text.

	With the HTML message dialog, a mailto link is swallowed, so the email address
	is routed through an action the add-on handles. In browse mode a mailto link
	opens the mail client on its own.
	"""
	emailHref = f"{ACTION_PREFIX}{CONTACT_EMAIL_ACTION}" if links else f"mailto:{CONTACT_EMAIL}"
	rows = (
		("Email", emailHref, CONTACT_EMAIL),
		("YouTube", CONTACT_YOUTUBE_URL, CONTACT_YOUTUBE_TEXT),
		("WhatsApp", CONTACT_WHATSAPP_URL, CONTACT_WHATSAPP_TEXT),
		("GitHub", CONTACT_GITHUB_URL, CONTACT_GITHUB_TEXT),
	)
	return "\n".join(
		f'<p>{escape(label)}: <a href="{href}">{escape(text)}</a></p>' for label, href, text in rows
	)


def searchBody(query, results, surahName, translationLabel, links=True):
	"""Build the page listing the ayahs that matched a search."""
	parts = [f"<h1>{escape('Search')}: {escape(query)}</h1>"]
	parts.append(f"<p>{escape(str(len(results)))} matches, {escape(translationLabel)}</p>")
	for surah, ayah, text in results:
		heading = escape(f"{surahName(surah)}, ayah {ayah}")
		if links:
			heading = f'<a href="{ACTION_PREFIX}{OPEN_ACTION}{surah}-{ayah}">{heading}</a>'
		parts.append(f"<h3>{heading}</h3>")
		parts.append(f"<p>{escape(text)}</p>")
	return "\n".join(parts)
