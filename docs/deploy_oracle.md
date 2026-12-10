# Deploy Aria on an Oracle Cloud free VM

About 45 minutes the first time. You do the account, VM and key steps yourself; one script then
installs and starts everything. Oracle's screens change now and then, so a button name may
differ slightly from what is written here.

**What you end up with:** `https://<your-name>.duckdns.org`, with the apply page, calls, the
HR dashboard and the privacy page, running all the time (no sleeping), with free HTTPS.

## 1. Oracle account (10 min)

1. Sign up at https://signup.cloud.oracle.com.
2. **Home region:** pick one near India, such as *India South (Hyderabad)* or *India West
   (Mumbai)*. It can't be changed later, and free VMs only run in the home region.
3. A card is asked for to confirm your identity. Always Free resources are not charged. Do not
   upgrade the account to "Pay As You Go" unless you decide to.

## 2. Create the VM (10 min)

1. In the Oracle console: **Compute → Instances → Create instance**.
2. **Name:** `aria`.
3. **Image:** *Canonical Ubuntu 24.04* (click "Change image").
4. **Shape:** click "Change shape" → *Ampere* → `VM.Standard.A1.Flex`, **2 OCPUs and 12 GB
   memory**. It should say "Always Free-eligible". 1 OCPU / 6 GB also works if 2 is refused.
5. **SSH keys:** choose "Generate a key pair for me" and **download the private key**. Save it as
   `C:\Users\shrim\.ssh\aria-oracle.key`.
6. Leave the rest as it is and click **Create**. Wait until it shows *Running*, then copy the
   **Public IP address**.

> "Out of capacity" is common for free Arm VMs. Try another *availability domain* in the same
> screen, try again later in the day, or try 1 OCPU / 6 GB.

## 3. Open ports 80 and 443 (5 min)

Oracle blocks web traffic twice: in its cloud network and in the VM. The setup script handles
the VM; you do the cloud part:

1. On the instance page, click the **Subnet** link → open its **Security List** (Default
   Security List).
2. **Add Ingress Rules**, twice:
   - Source CIDR `0.0.0.0/0`, IP protocol TCP, destination port `80`
   - Source CIDR `0.0.0.0/0`, IP protocol TCP, destination port `443`

## 4. Free domain name (5 min)

1. Go to https://www.duckdns.org and sign in.
2. Add a subdomain, for example `aria-screening` (so the address is
   `aria-screening.duckdns.org`).
3. In **current ip**, paste the VM's public IP and click **update ip**.

## 5. Prepare the server's settings (5 min)

On your laptop, make a copy of `.env` called `.env.server` in the project folder (it is
git-ignored and never packed). Then change these lines in `.env.server`:

```
WEB_ORIGIN=https://aria-screening.duckdns.org
TRUST_FORWARDED_FOR=true
DEMO_MODE=true
PRIVACY_CONTACT=your-email-for-data-requests
SESSION_SECRET=<a NEW random value, not the one on your laptop>
HR_USERS=<your email>=<hash>
```

- New session secret: `uv run python -c "import secrets; print(secrets.token_urlsafe(32))"`
- Password hash: `uv run python -m core.hr_auth`. Use a strong password: this login will be on
  the internet.
- LiveKit and Gemini keys stay the same as on your laptop.

## 6. Upload the code and settings (5 min)

In PowerShell, in the project folder:

```powershell
& "C:\Program Files\Git\bin\bash.exe" deploy/pack.sh
```

```powershell
scp -i $HOME\.ssh\aria-oracle.key aria.tar.gz .env.server ubuntu@<PUBLIC-IP>:~
```

The first time, answer `yes` to the "authenticity of host" question. If ssh complains the key
file's permissions are too open, run this once and try again:

```powershell
icacls $HOME\.ssh\aria-oracle.key /inheritance:r /grant:r "$($env:USERNAME):R"
```

## 7. Install and start (15 min, mostly waiting)

Log in to the VM:

```powershell
ssh -i $HOME\.ssh\aria-oracle.key ubuntu@<PUBLIC-IP>
```

Then, on the VM:

```bash
sudo mkdir -p /opt/aria
sudo tar -xzf ~/aria.tar.gz -C /opt/aria
sudo mv ~/.env.server /opt/aria/.env
sudo bash /opt/aria/deploy/setup.sh aria-screening.duckdns.org
```

The script installs Caddy, Node.js and the Python packages (exact locked versions), opens the
VM's firewall for ports 80 and 443, builds the web app, and starts five services. At the end it
prints each service's state (all should say `active`) and the API health line. Read any line that
starts with `WARNING`.

## 8. Check it works

From your **phone on mobile data** (another device, another network):

1. `https://aria-screening.duckdns.org/apply`: apply with a test resume.
2. Open the status link and take the call.
3. On the laptop: `https://aria-screening.duckdns.org/hr`, log in, and see the candidate appear
   in the ranked list after scoring.

That is the Phase 9 "done when" check.

## Updating later

Repeat step 6, then on the VM:

```bash
sudo tar -xzf ~/aria.tar.gz -C /opt/aria
sudo bash /opt/aria/deploy/setup.sh aria-screening.duckdns.org
```

Your data in `/opt/aria/data` and the settings in `/opt/aria/.env` are kept.

## When something goes wrong

| Problem | What to do |
|---|---|
| A service is not `active` | `journalctl -u aria-api -n 50` (or aria-worker, aria-web, aria-agent) |
| The site doesn't open, or no HTTPS | Check step 3 (both ports) and step 4 (the IP on DuckDNS), then `journalctl -u caddy -n 50` |
| HR login fails | `SESSION_SECRET` must be 32+ characters and `HR_USERS` filled; run the setup script again after editing `.env` |
| Calls don't connect | `journalctl -u aria-agent -n 50`; check the LiveKit keys in `.env` |
| Scoring never finishes | The Gemini free quota may be used up for the day (resets about 1:30 pm India time) |

## Good to know

- **Backups:** everything is in `/opt/aria/data` on the VM's disk. To keep a copy:
  `sudo tar -czf ~/aria-data-backup.tgz -C /opt/aria data`, then download it with `scp`.
- **Costs:** the VM, domain and HTTPS are free. Calls use LiveKit credit, capped by
  `DAILY_CALL_BUDGET_USD`.
- **Before real candidates:** read the Gemini data-use note in
  [docs/deploy_options.md](deploy_options.md).
- **Stopping it:** `sudo systemctl stop aria-api aria-worker aria-web aria-agent`, or terminate
  the instance in the Oracle console (this deletes its disk and data).
