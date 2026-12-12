# Quran reader for NVDA

Read the Quran in NVDA, in Arabic with English, Hindi or Urdu, and hear any ayah recited.

Made by Rosh Rehman, who is memorizing the Quran herself. No screen reader let her read, listen and follow along in Hindi, Urdu and English - so she built this add-on, and made it free for everyone.

## What it does

- NVDA+Alt+Q opens the list of the 114 surahs: number, name, meaning and ayah count, with a Continue line for the last ayah you played.
- A surah opens as a page in browse mode, one ayah per heading: the Arabic text first, then the translation. Use H to move ayah to ayah.
- Enter on an ayah heading plays that ayah's recitation. NVDA+Alt+Enter plays the ayah at the cursor, NVDA+Alt+S stops.
- Settings choose the translation (English Yusuf Ali, Hindi, Urdu) and the reciter (41 reciters).
- Search finds a word or phrase in the current translation and lists the matching ayahs.
- The bookmark saves itself on every ayah you play, and the About page lists the sources and the contact details.

On NVDA versions before 2026.3 the page opens without links; NVDA+Alt+Enter plays the ayah at the cursor.

## Install

From the NVDA Add-on Store, search for Quran reader. Or download `quranReader-<version>.nvda-addon` from the releases page and open it; NVDA installs it and asks you to restart.

## Sources and licensing

- Arabic text: [Tanzil](https://tanzil.net), CC BY 3.0. It is copied verbatim and unmodified, and the Tanzil copyright notice stays with it in `quran_ar.txt`. Tanzil asks that a link to tanzil.net is made wherever the text is used.
- Recitations: EveryAyah.com.
- English translation: Abdullah Yusuf Ali.
- Hindi translation: Suhel Farooq Khan and Saifur Rahman Nadwi.
- Urdu translation: Fateh Muhammad Jalandhry.

The translations come from [Tanzil](https://tanzil.net/trans/), whose terms allow them for non-commercial use only; that is why the add-on is free and carries no ads or donations. Each translation file keeps its Tanzil attribution block. Credits are also in the add-on's About page and in `doc/en/readme.html`.

## Source layout

Every source file sits at the root of this repository, so the whole add-on can be read in one place. `build.sh` assembles the layout NVDA requires (`manifest.ini`, `globalPlugins/quranReader/`, `doc/en/`) and zips it into `quranReader-<version>.nvda-addon`.

## Building

```sh
./build.sh
```

Produces `quranReader-<version>.nvda-addon` in the parent folder. The package is a plain zip: `manifest.ini` at the root, then `globalPlugins/` and `doc/`. No build tools beyond `zip` are needed.

## Contact

- Email: nooreeqalb@gmail.com
- YouTube: https://www.youtube.com/@noor-ehidaayat97
- WhatsApp: https://wa.me/919354729460
- GitHub: https://github.com/nooreeqalb-hub

## License

Code license: GNU General Public License, version 2 or later. See `LICENSE`.

The GPL covers the add-on code only. The Quran text and the three translations are separate works, are not relicensed under the GPL, and stay under Tanzil's terms as described above.
