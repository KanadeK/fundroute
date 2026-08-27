# Security and trust boundaries

FundRoute processes local finance-planning data without network access. The v0.1 threat model covers
untrusted JSON/allocation files and untrusted display text opened in HTML or spreadsheet software.

## Enforced boundaries

- Case input is capped at 1 MiB and verified allocation JSON at 8 MiB; both must be UTF-8.
- Duplicate keys, `NaN`/infinity, floats for money, unknown fields, duplicate IDs, invalid dates, unsafe
  identifiers, and excessive collections are rejected.
- Integer cents have a documented positive upper bound.
- Output directories must be new; FundRoute never overwrites an existing bundle.
- All user display text is escaped before entering HTML.
- CSV display cells beginning with `=`, `+`, `-`, or `@` receive a leading apostrophe.
- The HTML report is script-free and declares a restrictive Content Security Policy.
- Verification reloads a bounded JSON document, recomputes the plan, and compares canonical data.
- There are no runtime dependencies, network requests, credentials, subprocesses, plugins, or telemetry
  in the application package.

## Not a compliance control

FundRoute cannot establish that an encoded restriction matches a grant agreement, donor instruction,
law, policy, or accounting framework. Its source digest proves which bytes were used; it does not prove
those facts were complete or authorized. An authorized finance professional must review inputs and
posting decisions.

## Responsible reporting

Do not open a public issue for a vulnerability involving sensitive data. Follow the private reporting
instructions in the repository's [security policy](../SECURITY.md). Include a minimal synthetic
reproduction, affected version, and impact; never attach real nonprofit financial records.
