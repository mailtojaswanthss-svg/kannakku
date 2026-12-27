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
Use the health route directly. For interactive production checks, place a
trusted HTTPS proxy in front and preserve the original Host header. The
development server remains available for local HTTP browser checks.

## Public API controls

The production entry point requires HTTPS Origin and same-origin Fetch
Metadata on POST requests. The browser must allow first-party cookies.
Each accepted turn issues a five-minute HttpOnly Secure SameSite cookie.
Only the current reply parts can be spoken, once per occurrence. A new turn
replaces the allowance, including in other tabs sharing the cookie.
The worker stores only opaque session IDs, reply hashes, counters and expiry.
The production layer limits turns to 24 per visitor and 90 total per minute,
and speech requests to 180 per visitor and 360 total per minute. Very long
read-backs may hit these limits. API responses use no-store.

These checks complement the existing hourly and daily estimates. They do
not authenticate anonymous visitors or guarantee a billing ceiling. Do not
rely on Origin headers alone. Keep the provider balance limited, disable
automatic top-ups and monitor spend. Restarting resets in-memory limits.
The health route remains public and never contacts Sarvam.

## Staying awake

Render's free plan stops an app after 15 minutes without visitors, and waking it takes about a minute.
On Render, `production.py` opens our own `/health` page every 10 minutes, so there is nothing to set up.
It uses no Sarvam credits. One app awake all month needs 744 of the 750 free hours, so run no second free app.
If the app does stop, it can't wake itself. The next visitor does. Before judging, a paid plan is safer.

## After owner approval

1. Review and merge the chosen PRs. Connect this repository to Render and review
   render.yaml as a Blueprint. Check account eligibility, pricing and sleep limits
   before applying. render.yaml asks for deploys by hand, but late on
   26 December two pushes to main seem to have gone live by themselves. So treat every push to main as a deploy,
   and look at the service's own Auto-Deploy setting in Render.
2. Supply SARVAM_API_KEY as a secret in the dashboard. Keep FLASK_DEBUG off.
   "Write questions" for teachers uses an agent in this key's Sarvam account. If our agent is not there, the first request makes it, so there is nothing to set.
   If agents don't work at all, the log says "managed agents: used the backup", and the same model writes the questions without the agent.
   The voice help desk for teachers is off until two values are set. HELPDESK_AGENT is organisation/workspace/agent, three ids from Sarvam Voice Agents that are not secret.
   VOICE_AGENTS_API_KEY is a secret, from that dashboard's own settings: Voice Agents refuses SARVAM_API_KEY.
   Set "Max call length" to 3 minutes in that agent first: our page has the same limit, but only Sarvam's can't be got around. The agent needs a committed version.
   We allow 20 calls a day, at most about 210 rupees. A restart starts the count again.
   Voice notes for teachers need nothing new: they use SARVAM_API_KEY and ffmpeg, which the image has. A note of one minute costs 40 rupees,
   so we allow 2 a day for everybody and 1 an hour for each visitor. A restart starts that count again too, so watch the balance.
   Render provides PORT. Keep TRUSTED_PROXIES at 0 there: the app takes each visitor's address from Cloudflare's CF-Connecting-IP.
   On another host, everyone shares one hourly allowance until step 3 is done.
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
