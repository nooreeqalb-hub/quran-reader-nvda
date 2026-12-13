Quran reader 0.1.4.

- Fixes the freeze. NVDA could stop responding the first time the surah list was opened, and Escape brought it back. The surah list and the settings window now open centred on the screen, the way NVDA expects a dialog from an add-on to open, so they come to the front instead of holding NVDA still.
- Nothing is loaded at NVDA startup. The audio player is created the first time you play an ayah, and the network code is not loaded until something is actually downloaded.
- The slow steps now say what they are doing before they start: "Downloading the surah, ayah N. Please wait.", "Searching. Please wait.", "Building the page. Please wait."
- Settings are written in one step, so a crash can no longer leave a half written settings file behind.

Everything from 0.1.3 is here: 114 surahs in Arabic with English, Hindi or Urdu, ayah by ayah recitation from EveryAyah, bookmarks and translation search.

Install: open quranReader-0.1.4.nvda-addon, then restart NVDA. It installs over 0.1.3 and keeps your bookmark and your settings.

Free, no account, no ads, no tracking.

If it helps you, a star on the repo helps others find it.
