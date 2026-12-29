# Security Policy

Murmura keeps people's private situations in local files and passes text to the coding agent that runs it. Please report
security issues privately before opening a public issue.

## Supported Versions

The `main` branch and the latest published release are supported for security reports.

## Reporting a Vulnerability

Please email the maintainer or open a private GitHub security advisory if available.

Include:

- affected version or commit
- reproduction steps
- expected and actual behavior
- impact assessment
- suggested fix, if known

Do not include real names, messages or other private data in a report.

## Security Scope

Relevant issues include:

- one simulated person's private information reaching another person's prompt
- text in a case or reply that makes the host agent do something the user did not ask for
- script or markup from user text running in a report page
- a case, id or reply that reads or writes files outside the simulation folder
- private simulations ending up in a commit

## Maintainer Response

The maintainer aims to acknowledge valid reports within 7 days, provide an initial assessment within 14 days, and coordinate a fix or mitigation before public disclosure.

