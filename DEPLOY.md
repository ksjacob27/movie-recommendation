# Deploying movie-recommendation to AWS EC2

Architecture: a single small EC2 box runs **two containers** via docker-compose —
the Agno backend (`workbench:app`) and a **Caddy** reverse proxy that terminates
HTTPS. The React frontend is a static build hosted separately (Cloudflare Pages /
Vercel / Netlify) and calls the backend over HTTPS.

```
[ Static frontend (HTTPS) ]  --fetch-->  [ Caddy :443 ]  -->  [ backend :7777 ]
   Cloudflare/Vercel                         EC2 box            (private network)
```

## 0. One-time cleanup before deploying
- `workbench.db` (5.6 MB) is committed to git and holds agent memory. It is NOT
  copied into the image (see `.dockerignore`); the server uses a fresh volume.
  Optional: `git rm --cached workbench.db` and add it to `.gitignore` so future
  memory state isn't pushed to GitHub.
- Copy `.env.example` -> `.env` and fill in keys. `.env` is gitignored.

## 1. Launch the EC2 instance
- AMI: Amazon Linux 2023 (or Ubuntu 24.04). Type: **t3.micro**.
- Storage: 20–30 GB gp3.
- Security group inbound: 22 (SSH, your IP only), 80 and 443 (0.0.0.0/0).
- Allocate/associate an Elastic IP so the address is stable.

## 2. Install Docker on the box
```bash
sudo dnf install -y docker            # Amazon Linux 2023
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user      # re-login after this
# docker compose plugin:
sudo dnf install -y docker-compose-plugin  # or install compose v2 manually
```

## 3. Point a domain at the box (for HTTPS)
- Create a DNS A record, e.g. `api.yourdomain` -> the Elastic IP.
  (Namecheap gives a free domain in the GitHub Student Pack.)
- Edit `Caddyfile`: replace `api.example.com` with that hostname.
- No domain yet? Use the commented `:80` block in the Caddyfile and serve the
  frontend over HTTP too (browsers block HTTPS->HTTP calls).

## 4. Ship the code and run
```bash
git clone <your-repo> && cd movie-recommendation
cp .env.example .env && nano .env      # add OPENAI_API_KEY, EXA_API_KEY,
                                       # and CORS_ALLOWED_ORIGINS=<frontend URL>
docker compose up -d --build
docker compose logs -f backend         # watch it boot
```
Verify: `curl https://api.yourdomain/config` (or the AgentOS root) returns JSON.

## 5. Deploy the frontend
```bash
cd frontend
cp .env.production.example .env.production   # set VITE_API_BASE_URL=https://api.yourdomain
npm ci && npm run build                      # outputs frontend/dist
```
Upload `frontend/dist` to Cloudflare Pages / Vercel / Netlify (all free).
Then set `CORS_ALLOWED_ORIGINS` in the backend `.env` to that frontend URL and
`docker compose up -d` to reload.

## Updating later
```bash
git pull && docker compose up -d --build
```

## Security checklist
The repo now ships with several protections; the rest are AWS-console clicks.

**Already handled in these files**
- HTTPS + auto-renewing certs (Caddy).
- Backend port 7777 is never published to the host — only Caddy is public.
- Per-IP rate limiting: 12/min on `/teams/*` and `/agents/*`, 120/min overall
  (`Caddyfile` + `caddy.Dockerfile`).
- 256 KB request-body cap so nobody pushes huge prompts through to the LLM.
- Security headers on both the API (Caddy) and the static frontend (`_headers`).
- Secrets stay in `.env` (gitignored) and are never baked into images.
- CORS restricted to your frontend origin via `CORS_ALLOWED_ORIGINS`.

**You must do these in the AWS console / on the box**
- [ ] Security group: SSH (22) limited to **your IP only**; open only 80 + 443
      to the world.
- [ ] `chmod 600 .env` on the server.
- [ ] Enable auto security updates: `sudo dnf install -y dnf-automatic &&
      sudo systemctl enable --now dnf-automatic.timer`.
- [ ] SSH via key pair only (AWS AMIs disable password login by default —
      keep it that way).
- [ ] Set a **hard spend limit in the OpenAI dashboard** and an **AWS Budgets
      alarm** (~$10). This is the real backstop against a runaway bill.
- [ ] Rotate `OPENAI_API_KEY` / `EXA_API_KEY` if either ever landed in a git
      commit or a screenshot.

**Optional harder lock**
- Uncomment the `basic_auth` block in the `Caddyfile` to require a login on the
  whole API (stops bots; a browser frontend still has to embed the creds).
