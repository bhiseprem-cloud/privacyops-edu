# Authoritative Legal Sources

This document records the primary legal sources used by PrivacyOps Edu.

Primary sources must support the legal basis for each rule. Secondary summaries may help the team locate relevant provisions but should not replace authoritative sources.

| Instrument | Official source to consult | Status |
|---|---|---|
| Digital Personal Data Protection Act, 2023 | India Code — https://www.indiacode.nic.in/ | TO FETCH |
| Digital Personal Data Protection Rules, 2025, including corrigenda | Ministry of Electronics and Information Technology (MeitY) — https://www.meity.gov.in/ and the Gazette of India | TO FETCH |
| Commencement notifications for the Act and Rules | MeitY and the Gazette of India | TO FETCH |

## Source Verification Procedure

For every source, record:

- Exact document title
- Gazette notification number, where applicable
- Publication date
- Official source URL
- Date downloaded
- SHA-256 file hash of the downloaded PDF

To calculate a file hash in PowerShell, use:

`Get-FileHash .\document.pdf -Algorithm SHA256`

Do not commit downloaded legal documents to the repository unless their redistribution terms permit it.

The team must independently verify commencement dates, amendments, corrigenda, and applicability conditions before implementing legal rules.