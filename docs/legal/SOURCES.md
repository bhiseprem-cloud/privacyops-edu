# Authoritative Legal Sources

This document records the primary legal sources used by PrivacyOps Edu.

Primary sources must support the legal basis for each rule. Secondary summaries may help the team locate relevant provisions but must not replace authoritative sources.

## Source Inventory

| Instrument | Official source | Verification status |
|---|---|---|
| Digital Personal Data Protection Act, 2023 | [MeitY official PDF](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf) | PDF downloaded; metadata and hash recorded below; current amendment status requires verification |
| Digital Personal Data Protection Rules, 2025 | [MeitY official PDF](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) | Gazette metadata and hash recorded below; corrigenda and subsequent changes require verification |
| Commencement notification for the DPDP Act | [MeitY official PDF](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf) | Notification details and hash recorded below |
| DPDP Rules corrigenda | [MeitY official website](https://www.meity.gov.in/) | Exact corrigendum documents and their effects require verification |
| Digital Personal Data Protection (Removal of Difficulties) Order, 2026 | Official Gazette or a direct MeitY-hosted document | Existence, official document URL, contents, and legal effect require verification; do not rely on this entry until verified |

## Source Verification Procedure

For every source, record:

- Exact document title.
- Gazette notification number, where applicable.
- Publication date.
- Official source URL.
- Date retrieved or downloaded.
- SHA-256 hash of the downloaded file.
- Local file path, where applicable.
- Verification status and any outstanding checks.

To calculate a file hash in PowerShell, use:

```powershell
Get-FileHash "C:\path\to\document.pdf" -Algorithm SHA256
```

Replace the example path with the actual file path. Do not copy example paths or hashes into the project.

Do not commit downloaded legal documents to the repository unless their redistribution terms permit it.

The team must independently verify commencement dates, amendments, corrigenda, applicability conditions, and the current legal status of relevant provisions before implementing legal rules.

A recorded hash identifies the exact local file used; it does not independently establish that the document is authentic, current, or legally in force.

## Source Record: Digital Personal Data Protection Act, 2023

- Official source: https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf
- Document title: Digital Personal Data Protection Act, 2023
- Retrieval date: 2026-10-26
- Source verification: Official MeitY-hosted PDF downloaded; current amendment status requires verification.
- File hash (SHA-256): `4DEB23981D3010C8225A2FF6149E7243DC2268455B299E283AFEBDD7B72A7D15`
- Local file: `Downloads/DPDP_Act_2023.pdf`
- Gazette reference and publication details: Verify against the official document.
- Notes: Check subsequent amendments, notifications, and commencement dates before relying on a provision as currently in force.

## Source Record: Digital Personal Data Protection Rules, 2025

- Official source: https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf
- Document title: Digital Personal Data Protection Rules, 2025
- Gazette reference: G.S.R. 846(E)
- Gazette publication date: 13 November 2025
- Retrieval date: 2026-10-26
- Source verification: Gazette reference and publication date checked against the uploaded official Rules PDF.
- File hash (SHA-256): `EABC7D05E013144615D78DDC0E8B9C9AAC1920E814F4FAD38CE6560951F5AA08`
- Local file: `C:\Users\premb\Desktop\DPDP research papers\DPDP\Official DPDP Rules, 2025.pdf`
- Commencement schedule under Rule 1, as recorded from the document:
  - Rules 1, 2 and 17–21: effective on publication, 13 November 2025.
  - Rule 4: scheduled to commence one year after publication, on 13 November 2026.
  - Rules 3, 5–16, 22 and 23: scheduled to commence eighteen months after publication, on 13 May 2027.
- Corrigenda: Exact documents and any effects on relevant provisions still require verification.
- Notes: Check the commencement date applicable to each individual Rule. Map Rules to Act provisions only after checking the official text, applicable commencement dates, and subsequent amendments or notifications.

## Source Record: Commencement Notification for the DPDP Act

- Official source: https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf
- Document title: Notification appointing dates for commencement of provisions of the Digital Personal Data Protection Act, 2023
- Gazette reference: G.S.R. 843(E)
- Gazette date: 13 November 2025
- Gazette issue: No. 757
- Gazette identifier: CG-DL-E-14112025-267647
- File number: AA-11038/1/2025-CL&ES
- Retrieval date: 2026-10-26
- Source verification: Notification details verified against the uploaded two-page Gazette PDF.
- File hash (SHA-256): `6DF25CD8C76AC8EB18CAE81835D51D51128FFBF2ED13262843395EFDDF0998E5`
- Local file: `C:\Users\premb\Desktop\DPDP research papers\DPDP\Official commencement notification.pdf`
- Commencement schedule: The notification specifies commencement on publication, one year after publication, and eighteen months after publication for different provisions.
- Notes: Use the commencement date applicable to each individual provision. Section 6(9) has a different commencement date from Sections 6(1)–(8) and 6(10). Verify the notification against the official text before using the schedule in a production compliance assessment.

## Outstanding Verification Tasks

- Verify the DPDP Act's Gazette publication details and check whether amendments or other notifications have changed the applicable legal position.
- Check the official MeitY source for corrigenda to the Digital Personal Data Protection Rules, 2025, and document any changes that affect the project.
- Verify the existence, official text, date, and legal effect of the alleged Digital Personal Data Protection (Removal of Difficulties) Order, 2026 before relying on it.
- Maintain a record of the exact official documents reviewed, the dates of review, and any provisions affected.
- Review the legal register against the Act, Rules, commencement notification, and any verified subsequent instruments before treating requirements as confirmed.
- Clearly distinguish provisions already in force from provisions scheduled to commence later.
- Treat project-generated compliance assessments as informational assistance, not as a substitute for advice from a qualified legal professional.
