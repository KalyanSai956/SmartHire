# RoleVellum on Oracle Cloud

This deployment uses one Ubuntu virtual machine for Caddy, the Vite production build and FastAPI with CPU MiniLM and an internal LanguageTool server. Allow additional disk space and memory for model builds. Keep port 8081 private. Supabase continues to host authentication and PostgreSQL. Groq is optional. No domain, VM, database or billing plan is created by these files.

## 1. Choose the VM

In your OCI home region, create a public Ubuntu 24.04 LTS instance using the Always Free eligible VM.Standard.A1.Flex shape. A starting configuration is 1 OCPU, 6 GB RAM and the default boot disk. Check your tenancy's remaining allowance, storage, IP charges and the cost preview before creating anything. Stop if the preview shows charges. Capacity varies. Oracle can reclaim idle machines after a seven-day assessment. See [Oracle's Always Free terms](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).

Use a public subnet with an internet gateway. Restrict SSH port 22 to your administrator IP. Allow inbound TCP 80 and 443 in OCI and the VM firewall. Keep port 8000 and PostgreSQL private. Preserve the existing SSH and Oracle platform firewall rules. Point your domain's A record to the VM's public IP. Only publish an AAAA record if IPv6 reaches the same VM. A domain may cost money.

## 2. Copy the application

On Ubuntu, follow [Docker Engine's Ubuntu instructions](https://docs.docker.com/engine/install/ubuntu/) including the Compose plugin. Use a maintained Compose v2 or newer. From Windows PowerShell in the project directory, replace the SSH alias below with the one configured for this VM. The package script uses a source allowlist and excludes credentials, uploads, test code and Git history.

```powershell
python deploy/package.py
scp rolevellum-oci.tar.gz my-oci-vm:~/
ssh my-oci-vm
```

On Ubuntu, use a new folder for the initial deployment.

```sh
sudo systemctl enable --now docker
sudo docker compose version
mkdir -p ~/rolevellum
cd ~/rolevellum
tar -xzf ~/rolevellum-oci.tar.gz
umask 077
cp -n .env.example .env
chmod 600 .env
nano .env
```

## 3. Configure the private environment

- Set WEB_ORIGIN to your exact HTTPS origin, for example `https://app.example.org`, without a trailing slash or path. This is the Caddy hostname and the social preview origin.
- Set SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY from the same Supabase project. The publishable key is bundled into browser JavaScript. Never put a service key there.
- Copy DATABASE_URL with SSL and a URL-encoded password from the existing private configuration. Use the session pooler on 5432. Keep the existing USAGE_SECRET unchanged, otherwise quota continuity breaks. Copy SUPABASE_SERVICE_ROLE_KEY for account deletion. Set SUPABASE_JWT_SECRET only for legacy symmetric signing.
- Leave the Groq settings blank for local suggestions. The configured Llama 3.3 70B model is retired. Local fallback stays active unless it reappears in the account catalog. See the README for the four Groq settings. Check the provider plan separately. Keep secrets out of Git, screenshots and chat.
- In Supabase Auth set the production Site URL and allow the exact HTTPS /rewrite redirect. Keep email/password and Google enabled. Set the Google OAuth client origin to the HTTPS origin and use the Supabase callback URI shown by the Google provider. Check the consent screen branding.

## 4. Validate and launch

Use the Oracle Compose file explicitly. The default compose file starts a development API only. Run from the deployment root.

```sh
sudo docker compose -f compose.oracle.yml config --quiet
sudo docker compose -f compose.oracle.yml build
sudo docker compose -f compose.oracle.yml run --rm --no-deps api python -m backend.setup_db
sudo docker compose -f compose.oracle.yml up -d --wait
sudo docker compose -f compose.oracle.yml ps
```

The database check is read-only. If it fails, fix the configuration first. For a new database, review backend/schema.sql and apply it in Supabase before retrying. Existing installations need no schema change for this release. Caddy issues and renews certificates when DNS and ports 80 and 443 are ready. The proxy flushes streamed progress immediately. Confirm from outside the VM using your own hostname.

```sh
curl -fsS https://app.example.org/api/health
curl -s -o /dev/null -w '%{http_code}\n' https://app.example.org/api/usage
curl -fsS https://app.example.org/history | grep RoleVellum
```

Expect a healthy JSON response, a 401 without login, and the frontend title. Health only checks API liveness. Test email and Google in separate sessions, upload a synthetic resume, answer one question, skip another, optimize, verify progress and download both PDFs. A changed run uses a real credit. Check that another account cannot open that result. Verify account deletion with a disposable user before inviting others.

## 5. Operations

- Check logs with `sudo docker compose -f compose.oracle.yml logs --tail 80`. Do not publish logs containing account or run identifiers.
- Keep a secure backup of .env and the previous release outside the VM. Keep the Supabase project backed up. Containers restart after reboots or process exits. A reclaimed VM requires a replacement, DNS update and redeployment. A health check alone does not restart a hung process.
- For updates, unpack into a fresh release directory, restore the private .env and run the build and launch checks with the same Compose project name (`-p rolevellum`). For rollback use the previous release directory with that project name and rebuild. Avoid removing the certificate volumes.
- To stop service use `sudo docker compose -f compose.oracle.yml stop`. Review retention, provider quotas, monitoring and the legal pages before launch.
