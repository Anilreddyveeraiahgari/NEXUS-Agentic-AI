# Security Policy

## Supported Version

NEXUS Agentic AI v0.1.0 is maintained as a portfolio
demonstration application.

## Security Controls

- JWT authentication and Argon2 password hashing
- Role-based access control and conversation isolation
- Request validation, rate limiting and input guardrails
- Human review for sensitive requests
- Non-root application containers
- Gitleaks and Trivy security scanning

## Vulnerability Management

High and critical container findings are evaluated through
GitHub Actions.

The patched Alpine frontend test image passed local
vulnerability scanning.

The Debian-based backend retains unresolved upstream package
findings. Strict vulnerability scanning remains enabled
until these findings can be remediated.

Current scan results:
https://github.com/Anilreddyveeraiahgari/NEXUS-Agentic-AI/actions

## Reporting Security Issues

Report suspected vulnerabilities privately to the repository
maintainer. Do not publish credentials, tokens, personal
information or sensitive exploitation details.
