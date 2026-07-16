# Security Notes
- Change `SECRET_KEY` before deployment.
- Terminate TLS at a trusted reverse proxy.
- Keep PostgreSQL and Redis on private networks.
- Restrict CORS and trusted hosts.
- Use least-privilege database accounts.
- Preserve audit logs outside the application database for regulated deployments.
- Add SSO/OIDC, MFA, IP policies and SIEM integration where required.
- Review every stock-adjustment and cycle-count permission against your segregation-of-duties policy.
