# Deploying movie-recommendation to AWS EC2 (all-in-one)

One small EC2 box runs **two containers** via docker-compose:

- **backend** — the Agno AgentOS server (`workbench:app`), private on the
  internal network.
- **caddy** — builds the React frontend, serves it as static files, and
  reverse-proxies `/api/*` to the backend. Handles automatic HTTPS.

Everything lives on a single origin, so there's **no CORS and one TLS cert**:

```
https://movierecommender.me/          -> React SPA        (served by Caddy)
https://movierecommender.me/api/...   -> backend :7777    (proxied by Caddy)
```

## Before you start — 3 things
1. **OpenAI API key** (`sk-...`) with a spend limit set at platform.openai.com.
2. **Exa API key** from dashboard.exa.ai.
3. The domain **movierecommender.me** (free via the GitHub Student Pack) — now
   detached from your portfolio and ready to use.

## 1. Launch the EC2 instance (AWS console)
- AMI: **Amazon Linux 2023**. Type: **t3.micro**. Storage: **20 GB gp3**.
- Security group inbound rules:
  | Type | Port | Source |
  |------|------|--------|
  | SSH  | 22   | **My IP only** |
  | HTTP | 80   | Anywhere (0.0.0.0/0) |
  | HTTPS| 443  | Anywhere (0.0.0.0/0) |
- Create/download a key pair (`.pem`).
- **Elastic IPs → Allocate → Associate** to the instance. Note the IP.

## 2. Point the domain at the box (Namecheap → Advanced DNS)
The apex must resolve to your EC2 box, so remove the old GitHub Pages records first.
- **Delete** the four GitHub A-records on `@` (185.199.108–111.153) and the
  `www` CNAME the Pages setup added.
- **Add** an A record:  Host `@`  →  Value = your **Elastic IP**.
- (Optional) Add A record:  Host `www`  →  same Elastic IP.

DNS can take a few minutes. Verify with `dig +short movierecommender.me`.

## 3. Set up Docker on the box
```bash
chmod 400 ~/Downloads/your-key.pem
ssh -i ~/Downloads/your-key.pem ec2-user@<ELASTIC_IP>

sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
sudo mkdir -p /usr/libexec/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
  -o /usr/libexec/docker/cli-plugins/docker-compose
sudo chmod +x /usr/libexec/docker/cli-plugins/docker-compose
exit    # log out/in so the docker group applies
```

## 4. Ship it
```bash
ssh -i ~/Downloads/your-key.pem ec2-user@<ELASTIC_IP>
git clone https://github.com/ksjacob27/movie-recommendation.git
cd movie-recommendation

cp .env.example .env
nano .env            # set OPENAI_API_KEY and EXA_API_KEY
chmod 600 .env

docker compose up -d --build      # first build takes a few minutes
docker compose logs -f            # watch both containers boot
```

Open **https://movierecommender.me** — Caddy fetches a cert on first hit, the
React app loads, and asking for a recommendation calls `/api/...` on the same
origin. Done.

> Changing the domain? Edit the site label in `Caddyfile` (and rebuild the
> frontend if the app URL changes): `docker compose up -d --build`.

## Updating later
```bash
git pull && docker compose up -d --build
```

## Security checklist
**Handled by these files**
- HTTPS + auto-renewing certs (Caddy).
- Backend never exposed to the host — only Caddy is public (ports 80/443).
- Single origin → no CORS surface.
- Per-IP rate limiting: 12/min on `/api/teams/*` and `/api/agents/*`.
- 512 KB request-body cap.
- Security headers on all responses.
- Secrets stay in `.env` (gitignored), never baked into images.

**You must do these**
- [ ] Security group: SSH limited to **your IP**; only 80 + 443 open to all.
- [ ] `chmod 600 .env` on the server.
- [ ] Auto OS updates: `sudo dnf install -y dnf-automatic &&
      sudo systemctl enable --now dnf-automatic.timer`.
- [ ] **Hard spend limit in the OpenAI dashboard** + an **AWS Budgets alarm**
      (~$10). This is the real backstop against a runaway bill.
- [ ] Rotate keys if either ever landed in a commit or screenshot.

**Optional harder lock** — uncomment the `basic_auth` block pattern in the
`Caddyfile` docs to require a login on `/api/*`.
