# Security Policy

## Supported versions

Security fixes are provided for the latest published PartTurn release.

## Reporting a vulnerability

Please use
[GitHub's private vulnerability reporting](https://github.com/KanadeK/partturn/security/advisories/new).
Do not include an exploit, private score, or sensitive path in a public issue.
Include the affected version, operating system, minimal reproduction, impact,
and whether the input can cross the 20 MiB boundary.

## Security model

PartTurn is an offline local CLI. The runtime has no network dependency,
telemetry, subprocess execution, template evaluation, or plug-in loading. It
accepts untrusted MusicXML at the filesystem boundary, limits files to 20 MiB,
rejects DTD declarations before using the standard-library XML parser, and
writes only to the requested output directory. The source score cannot be the
MusicXML output target.

PartTurn does not claim that XML parsing is a sandbox. Run untrusted files with
the same account and filesystem permissions you would use for any local
document tool.
