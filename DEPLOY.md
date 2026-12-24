# Render deployment checklist

The Docker service runs Python 3.12, FFmpeg and Gunicorn with one worker and
eight threads. The in-memory spend counter is per process and resets on restart.
Use one instance. Set a provider-side spending limit before opening access.
The image needs no database, disk, model weights or private media.

## Local verification

Build with `docker build -t kannakku .` and run with
`docker run --rm -p 127.0.0.1:10000:10000 -e SARVAM_API_KEY -e TRUSTED_PROXIES=0 kannakku`
from a shell with the key already exported. Keep secrets out of build arguments,
logs, source control and shell history. Only use a trusted Docker host.
A non-secret dummy value is enough for typed checks. Missing keys prevent startup.
GET /health checks the process, not the validity of the provider credentials.
Open http://localhost:10000 and try a typed equation.

## After owner approval

1. Review and merge the chosen PRs. Connect this repository to Render and review
   render.yaml as a Blueprint. Check account eligibility, pricing and sleep limits
   before applying. Deploy manually from main. No automatic redeploys are required.
2. Supply SARVAM_API_KEY as a secret in the dashboard. Keep FLASK_DEBUG off.
   Render provides PORT. Keep TRUSTED_PROXIES at 0 for initial isolated testing.
   The proxy address may then share a single hourly allowance across visitors.
3. Before public use, verify the forwarded address chain with the host. Configure
   TRUSTED_PROXIES only for the exact number of trusted forwarding hops. Confirm
   distinct client networks have separate allowances. Do not add extra instances.
4. Confirm HTTP redirects to HTTPS, certificate validity and /health returning
   HTTP 200 with {"ok":true}. Exercise microphone permission, a typed line,
   an audio line, ambiguity, and read-back over the public HTTPS origin. Check
   that credentials and user content are absent from logs. Do not enable request
   body logging. Roll back to the previous verified image if a check fails.

Local checks passed for startup guards, pip check, FFmpeg, Docker health,
non-root execution and a temporary local TLS proxy. Hosted TLS, proxy count,
provider billing and public availability require separate verification.

[Render web services](https://render.com/docs/web-services) ·
[Blueprint fields](https://render.com/docs/blueprint-spec) ·
[HTTPS](https://render.com/docs/tls) ·
[Health checks](https://render.com/docs/health-checks)
