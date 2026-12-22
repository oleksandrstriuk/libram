<div align="center">

<img src="assets/logo.png" alt="Libram logo" width="128" height="128">

# Libram

**A small, portable notepad for Windows in which every note is encrypted with its own password.**

<sub>*libram* (n.): a book of secret knowledge</sub>

<a href="https://github.com/oleksandrstriuk/libram/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/oleksandrstriuk/libram?label=release&color=243a5c"></a>
<a href="https://github.com/oleksandrstriuk/libram/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/oleksandrstriuk/libram/total?color=243a5c"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/github/license/oleksandrstriuk/libram?color=243a5c"></a>
<br>
<img alt="Platform: Windows 10 | 11" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6">
<a href="#cryptography"><img alt="Encryption: AES-256-GCM" src="https://img.shields.io/badge/encryption-AES--256--GCM-2e7d32"></a>
<a href="#cryptography"><img alt="KDF: Argon2id" src="https://img.shields.io/badge/KDF-Argon2id-2e7d32"></a>
<img alt="Install: not required" src="https://img.shields.io/badge/install-not%20required-555555">
<a href="#development"><img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white"></a>

<br>

<a href="https://github.com/oleksandrstriuk/libram/releases/latest/download/Libram-portable.zip"><img alt="Download Libram-portable.zip" src="https://img.shields.io/badge/Download-Libram--portable.zip-243a5c?style=for-the-badge"></a>

[Download](#download) · [Build from source](#building-the-portable-app) · [Usage](#using-the-portable-app) · [Security](#threat-model) · [File format](#file-format)

</div>

## Features

- **One password per note.** Opening a note needs that note's password, and a
  wrong password never reveals partial content.
- **Portable.** A folder with `Libram.exe` in it. No installer and no admin
  rights. It writes no registry entries and nothing outside its own folder.
- **Auto-lock.** An open note is closed after 5 minutes of inactivity.
- **Encrypted.** Argon2id key derivation and AES-256-GCM, with every
  change to a file detected.

> [!WARNING]
> **There is no password recovery.** If you forget a note's password, that note
> is permanently lost. The app says this every time you set a password.

## Download

Get **[Libram-portable.zip](https://github.com/oleksandrstriuk/libram/releases/latest/download/Libram-portable.zip)**
from the [latest release](https://github.com/oleksandrstriuk/libram/releases/latest)
(Windows 10/11, 64-bit). Unzip it anywhere and run `Libram\Libram.exe`.
Each release lists the zip's SHA-256 checksum; you can check your copy with
`Get-FileHash Libram-portable.zip` in PowerShell.

The exe isn't code-signed, so Windows will likely show *"Windows protected your
PC"* the first time: click **More info → Run anyway**. If you'd rather not trust
a prebuilt binary, build it yourself from source as described below.

## Building the portable app

You need Windows 10 or 11 and [Python 3.9+](https://www.python.org/downloads/)
(the python.org installer includes Tkinter; the Microsoft Store version also
works).

```powershell
git clone https://github.com/oleksandrstriuk/libram.git
cd libram
powershell -ExecutionPolicy Bypass -File build.ps1
```

`-ExecutionPolicy Bypass` applies only to that one PowerShell process and
changes no settings.

The script creates `.venv-build\` in the project folder, installs
`cryptography` and PyInstaller into it, runs the unit tests (the build stops if
any fail) and produces:

```
dist\Libram\                <- the portable app, run Libram.exe
  Libram.exe
  _internal\                bundled Python, Tk and cryptography
  README.txt
  notes\                    created on first run, one .libram file per note
dist\Libram-portable.zip    <- the same folder, zipped for copying
```

## Using the portable app

Unzip or copy the `Libram` folder anywhere (Desktop, Documents or a USB
stick) and run `Libram.exe`.

- **Notes** always stay in the `notes\` folder next to `Libram.exe`. Back
  them up by copying that folder. Help → About Security shows its location.
- **Read-only locations:** if the folder isn't writable (a locked USB stick, or
  `Program Files`), Libram shows an error and exits. It never quietly saves
  notes somewhere else.
- **First run:** the exe isn't code-signed, so Windows may show *"Windows
  protected your PC"*. Click **More info → Run anyway**. If you downloaded the
  zip, open its Properties and tick **Unblock** before extracting.
- **Antivirus:** some products are suspicious of PyInstaller apps in general.
  If yours quarantines `Libram.exe`, building it yourself (as above) and
  adding an exclusion is the usual fix.

| Action | How |
| --- | --- |
| New note | File → New Note or `Ctrl+N`. Asks for a title, then the password twice. |
| Open note | File → Open, `Ctrl+O`, or double-click a title in the left list. |
| Save | `Ctrl+S` |
| Close note | `Ctrl+W` (asks to save if there are changes) |
| Lock now | `Ctrl+L` |
| Rename / Change password / Delete | **Note** menu |

**Auto-lock:** after 5 minutes without keyboard or mouse activity, the open
note is closed and cleared from the window. Unsaved edits are saved first,
encrypted with the note's key, so no work is lost. The timer is paused while a
dialog is open.

Passwords for new notes must be at least 8 characters.

Optional environment variables:

- `LIBRAM_DIR`: store notes in a different folder.
- `LIBRAM_AUTOLOCK_MINUTES`: inactivity timeout (default `5`).

## Development

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_libram.py          # notes go to %USERPROFILE%\.libram\notes
```

## Tests

```bash
python -m unittest -v
```

The tests cover: an encrypt/decrypt round trip (with fast and with the real
default KDF parameters), wrong password, tampered ciphertext, tampered title,
tampered nonce, truncated or garbage files, hostile KDF parameters, password
change, the file store, the portable notes-folder logic and the read-only
folder error.

## Code layout

| File | Purpose |
| --- | --- |
| `libram/crypto.py` | Argon2id key derivation, AES-256-GCM, file format. No UI code. |
| `libram/storage.py` | One file per note, atomic writes, title listing. |
| `libram/app.py` | Tkinter UI, password dialogs, auto-lock, Windows startup tweaks. |
| `run_libram.py` | Entry point (used by the PyInstaller build and for development). |
| `build.ps1`, `packaging/` | Portable Windows build: script, exe version info, README for the zip. |
| `assets/libram.ico`, `assets/logo.png` | App icon and README logo. |
| `tests/` | Unit tests (`test_crypto.py`, `test_platform.py`). |

## Cryptography

- **Key derivation:** Argon2id (64 MiB, 3 iterations, 4 lanes) with a random
  16-byte salt per note, giving a 32-byte key. The parameters are stored in each
  file, so they can be raised later. Passwords are Unicode-NFC-normalized first.
- **Encryption:** AES-256-GCM with a fresh random 96-bit nonce on every save.
  The whole header, title included, is authenticated, so changing any byte makes
  decryption fail with "Wrong password, or the note file is corrupted or was
  modified". No partial plaintext is ever shown.
- **Changing a password** creates a new salt and key and re-encrypts the note.
- **Hostile files:** KDF parameters are bounds-checked on read (at most 1 GiB,
  20 iterations, 16 lanes), so a crafted file can't hang or exhaust the app.

## File format

One file per note, `<16 random hex chars>.libram`. The name reveals nothing about
the title. Integers are big-endian.

```
offset  size  field
0       4     magic "LBRM"
4       1     format version (1)
5       1     KDF id (1 = Argon2id)
6       4     Argon2 time cost (iterations)
10      4     Argon2 memory cost (KiB)
14      4     Argon2 parallelism (lanes)
18      1     salt length (16)
19      16    salt
35      1     nonce length (12)
36      12    nonce
48      2     title length n (bytes)
50      n     title, UTF-8, plaintext (authenticated)
50+n    ...   AES-256-GCM ciphertext of the UTF-8 note body, followed by the 16-byte tag
```

Titles are stored **unencrypted but authenticated**: each note has its own
password, so an encrypted title couldn't be listed without opening the note.
Anyone with the files can read titles but can't change them without breaking
decryption. Don't put secrets in titles.

## Threat model

**Protects against:**

- Someone who gets the note files (stolen disk, backups, a synced folder) but
  not the passwords.
- Tampering or corruption. It is detected, and modified content is never shown.
- Plaintext written to disk by the app. Notes and passwords never reach disk,
  logs or temp files.
- A note left open on an unattended screen. Auto-lock drops it from memory.

**Does not protect against:**

- Malware, keyloggers, or anyone who can read memory while a note is open.
  Python can't securely wipe memory.
- Swap, hibernation files, crash dumps and the clipboard. Use full-disk
  encryption for the first three.
- Weak passwords, or forgotten ones. There is no recovery.
- Visible metadata: titles, note count and sizes, modification times, and
  Windows recording that the exe ran.
- Deletion, or rollback to an older valid copy, by anyone who can write to the
  folder.

## Out of scope

Cloud sync, rich text, password recovery, and mobile.

## License

[MIT](LICENSE)
