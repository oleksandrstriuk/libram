# Security Policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please do not open a public issue for security problems.

Report privately through GitHub: open the Security tab of this repository and
choose "Report a vulnerability". Include the Libram version, steps to
reproduce, and the impact you expect. I will acknowledge a report within
a few days and aim to publish a fix and an advisory once it is resolved.

## Scope

In scope: flaws in the cryptography or key handling (`libram/crypto.py`),
the on-disk format (`libram/storage.py`), and the portable build.

Known and documented limits, not vulnerabilities:

- Note titles are stored in plaintext (authenticated, not encrypted).
- There is no password recovery.
- The release exe is unsigned. Verify the SHA-256 shown in the release notes.
