# Security policy

## Reporting a vulnerability

Please do not publish exploitable details in a public issue. Until a private security contact is configured, contact the repository owner through the private contact method listed on their Git hosting profile.

## Sensitive data

Never include API keys, access tokens, provider credentials, private source code, or real agent logs in issues or pull requests. The controller writes agent output and run logs locally; treat those files as potentially sensitive.

## Security posture

This project is experimental. It launches external coding-agent processes with the permissions of the current user. It is not a sandbox and does not enforce provider billing limits. Use disposable projects or version-controlled working copies until the execution and isolation model has been independently reviewed.
