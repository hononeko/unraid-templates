# Hononeko Unraid Community Apps Templates

Official [Unraid Community Apps](https://unraid.net/community/apps) template repository for self-hosted applications maintained by [Hononeko](https://hononeko.app).

## Available Templates

| App | Image | Docs | Template |
| :--- | :--- | :--- | :--- |
| **[Miru](https://hononeko.app/miru/)** | `ghcr.io/hononeko/miru:2` | [Setup Guide](https://hononeko.app/miru/guide/) · [GitHub](https://github.com/hononeko/miru) | [`templates/miru.xml`](templates/miru.xml) |

## Installing Miru on Unraid

1. **Create and own the appdata directory** (Miru runs rootless as `99:100` `nobody:users` in a shell-less Distroless container — creating it first prevents Docker from auto-creating it as `root:root`):
   ```sh
   mkdir -p /mnt/user/appdata/miru
   chown 99:100 /mnt/user/appdata/miru
   ```
2. **Bypass Unraid FUSE (`shfs`) for SQLite WAL:** Miru uses SQLite in WAL mode with 256 MiB `mmap` and a 4-connection read pool. Either enable **Exclusive Access** on your `appdata` share (Unraid 6.12+: *Settings → Global Share Settings → Permit exclusive shares*, with `appdata` set to primary cache pool only and no secondary storage), or change **Data Path** in the template to your direct cache pool path (for example `/mnt/cache/appdata/miru`).
3. **Generate two 32+ character secrets** in the Unraid terminal:
   ```sh
   openssl rand -base64 48   # MIRU_ENCRYPTION_KEY (back up separately!)
   openssl rand -base64 48   # AUTH_SESSION_SECRET
   ```
4. **Install Miru** from the **Apps** tab in Unraid, paste both secrets into **Encryption Key** and **Session Secret**, and click **Apply**.
5. Open the WebUI (`http://<unraid-ip>:8080`), create the initial admin account, and connect your **Plex**, **Jellyfin**, **Silo**, **Navidrome/OpenSubsonic**, or **Dispatcharr** servers under **Admin → Servers**.

> [!NOTE]
> - **SQLite backups over SMB:** Miru writes hot backups under `/data/backups` with owner-only `0700`/`0600` permissions (`99:100`). Download backup archives directly from **Admin → Backups** in Miru's WebUI (or configure encrypted off-site S3/R2/B2 backups there).
> - **Distroless container (no shell):** Miru runs on a hardened shell-less Distroless image, so Unraid's **Console** button will not open a shell—use Unraid's **Logs** view for diagnostics.
> - **Memory ergonomics:** Miru bounds JVM heap ergonomics automatically (`32 MiB` initial, `512 MiB` max on hosts without a container memory limit); add `--memory=1g` (or similar) to **Extra Parameters** only if you want a hard Docker container limit.

## Local Validation

```sh
xmllint --noout ca_profile.xml templates/*.xml
python3 scripts/validate.py
```

Before publishing new templates or edits, run **Validate** and **Scan** at [`ca.unraid.net/submit/new`](https://ca.unraid.net/submit/new).
