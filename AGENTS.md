# Agent & Contributor Guidelines (`AGENTS.md`)

Official Unraid Community Apps (CA) template repository for [Hononeko](https://hononeko.app) self-hosted applications (starting with [Miru](https://hononeko.app/miru/)). Consumed directly by Unraid's Community Applications scanner (`ca.unraid.net`).

All automated agents and human contributors must follow the rules in this document.

## 1. Quality Gates

Before committing, all of these must pass:

```bash
xmllint --noout ca_profile.xml templates/*.xml
python3 scripts/validate.py
```

CI (`.github/workflows/validate.yml`) also lints workflows with `hononeko/actions/lint-actions@v1`.

## 2. Rules

* **Unraid CA compatibility:** Keep `ca_profile.xml` at the repository root and one Docker XML template per app under `templates/`. Keep `<Overview>` plain text only (no HTML tags and no mid-paragraph hard line breaks).
* **Self-hosted icons:** Store app and maintainer icons in `icons/` as non-animated PNG/SVG assets referenced via `https://raw.githubusercontent.com/hononeko/unraid-templates/main/icons/...`.
* **Floating major image tags:** Pin `<Repository>` to a floating major tag (for example `ghcr.io/hononeko/miru:2`) rather than per-patch tags to avoid noisy XML churn while shielding Unraid users from breaking major upgrades.
* **Rootless Unraid ergonomics:** Containers without `PUID`/`PGID` wrappers run with `<ExtraParams>--user 99:100</ExtraParams>` (`nobody:users`); document one-time folder ownership (`chown 99:100`) and SQLite WAL Exclusive Access / direct pool guidance in `<Requires>` and `<Overview>`.
* **No secrets in templates:** Every secret `<Config>` must set `Mask="true"`, `Default=""`, and an empty element value. Never commit default keys, tokens, or credentials.
* **Pinned dependencies:** Third-party GitHub Actions are pinned by commit SHA with a version comment; `hononeko/actions` uses its `v1` tag.

## 3. Commits

[Conventional Commits](https://www.conventionalcommits.org/), enforced locally by `.githooks/commit-msg` (`git config core.hooksPath .githooks`).

## 4. Repository Structure

```text
.
├── .githooks/commit-msg       # Conventional Commits hook
├── .github/workflows/         # XML/CA schema validation & action linting
├── ca_profile.xml             # Unraid Community Apps maintainer profile
├── icons/                     # Repo-hosted PNG icons (referenced via raw.githubusercontent.com)
├── scripts/validate.py        # Automated XML & CA template contract validator
├── templates/                 # One Unraid CA v2 XML file per Docker app
├── AGENTS.md                  # This file
├── LICENSE                    # Apache-2.0 (OSI-approved, required by CA)
└── README.md
```
