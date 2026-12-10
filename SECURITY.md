# Security Policy

## Supported versions

Security fixes are currently intended for the latest version on the `main` branch.

## Reporting a vulnerability

Please do not publish exploit details, private files, credentials, or personal data in a public GitHub Issue.

If GitHub's **Private vulnerability reporting** is enabled for this repository, use the repository's **Security → Report a vulnerability** flow. Otherwise, contact the maintainer privately through the GitHub profile and provide a concise description, impact, and reproduction steps.

## Data handling

AFTERGLOW FM is a local desktop application. Its SQLite library may contain local file paths and listening-library metadata. Do not upload personal databases, audio tracks, custom artwork, environment files, access tokens, or private keys to this repository.

## Scope of automated checks

The repository's GitHub Actions workflow runs Python syntax compilation and a dependency vulnerability audit. These checks do not prove that the application is free of vulnerabilities.
