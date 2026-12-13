# Turan Oto Yardim

A Windows desktop application and Vencord userplugin communicate with the
Discord client over `127.0.0.1`. Python validates events, manages configuration
and persistent state, and performs optional research. Vencord performs client
message actions through its existing Discord helper.

## Safety and behavior

- Every automated feature is disabled by default.
- A buyrun message is eligible only when ticket automation and buyrun are
  enabled, the server and category match, the channel was created after the
  Python application started, the requester is not excluded, and channel
  history and staff roles were completely checked.
- No buyrun is sent if a member with the configured staff role already replied.
- Incomplete history or unavailable member-role data causes a fail-closed skip.
- Ticket actions are stored in SQLite. Failed actions are not automatically
  retried, preventing duplicate messages after an uncertain delivery.
- Character approval, rejection, and other administrative decisions are never
  automated. Character and Booster results are informational only.
- OCR clicking/typing and Discord account-token access have been removed.
- The bridge binds only to `127.0.0.1`; its token is never logged.

## Installation

### Python desktop application

1. Install Python 3.10+ with Tcl/Tk enabled. Optional tray and global hotkey
   support is installed by `kur.bat` from `requirements.txt`.
2. Run `baslat.bat` or `py TuranOtoYardim.py` from the repository directory.
3. On first run, configuration is created at
   `%APPDATA%\TuranOtoYardim\config.json`. A previous `settings.json` can migrate
   the old custom reply, port, and follower threshold; automation stays disabled.
   Copy the new bridge token from the UI and keep it secret.
4. Run `exe-yap.bat` to build a Windows executable with PyInstaller. Tesseract
   and OCR packages are no longer required.

The application uses only the Python standard library. Run tests with:

```powershell
py -m unittest discover -s tests -v
```

### Vencord userplugin

1. Copy the tracked plugin source into the Vencord repository. Replace the
   destination with your Vencord checkout path:

   ```powershell
   New-Item -ItemType Directory -Force "C:\path\to\Vencord\src\userplugins\turanKarakter"
   Copy-Item -Path .\vencord\turanKarakter\* `
     -Destination "C:\path\to\Vencord\src\userplugins\turanKarakter" -Recurse -Force
   ```

   Vencord ignores `src/userplugins/`; the canonical, versioned plugin source
   is therefore kept in this repository under `vencord/turanKarakter/`.
2. Build the userplugin using the Vencord instructions and restart Discord.
3. In the plugin settings, enter the Python application's bridge port and
   token. Do not share the token or Discord account session data.
4. In the Python window, configure the guild, ticket category, staff role,
   Booster role, notification channel, and character application channel IDs.
   Copy IDs with Discord Developer Mode enabled.

From the Vencord repository directory:

```powershell
pnpm test:ts
pnpm lint
pnpm build --dev
```

## Configuration

`config.example.json` shows the supported schema. Never commit a real token.
Set `TURAN_CONFIG` to use a different local configuration path.

- `features.ticket_automation`, `features.buyrun_message`, and `buyrun.enabled`
  must all be true for ticket messages to be sent.
- `features.turkish_character_check` reports names containing any of
  `U+00E7, U+011F, U+0131, U+0130, U+00F6, U+015F, U+00FC` with
  "Turkce karakter var, kontrol et."
- `features.booster_check` reports "Booster, kontrol et." only when Vencord
  verifies the configured role or premium status. Unknown status is reported
  as unknown and is never treated as a Booster.
- `features.famous_person_check` requires a single exact Wikidata person match
  and the official Instagram Graph API follower count. Without API credentials,
  no verified follower count is claimed and manual review is requested.
- `features.character_rule_check` keeps the legacy name/length/digit/banned-word
  checks as informational notices only; it never creates an approval decision.

Famous-person research requires Meta-approved Instagram Graph API access, a
Business/Creator account, and a valid API version. Credentials stay in the local
config and are not logged. Meta access and usage terms apply. Ambiguous
same-name Wikidata results are not guessed.

## Bridge API

- `GET /ping`, `GET /config`
- `POST /event` (`ticket_open` or `character_application`)
- `POST /ack` (ticket message delivery result)
- Authentication header: `X-Turan-Token`
- JSON requests are limited to 64 KiB and validated; requests have a timeout
  and only allowlisted routes are accepted.

Vencord sends a Discord message only for an action returned by Python. No ticket
action is created if history verification is incomplete.

## Troubleshooting

- **Port is busy:** change the port or close the process using it, then restart
  Python.
- **Vencord returns 401:** verify the port and token match on both sides.
  Tokens and Discord IDs are not logged.
- **Buyrun was skipped:** check feature switches, guild/category/role IDs,
  channel creation time, exclusions, and history verification. Incomplete
  history intentionally prevents sending.
- **No Booster/character result:** verify guild/channel IDs and that member
  information is available to the client.
- **No follower result:** check Graph API permissions, API version, and
  Business account ID. Search errors are never interpreted as over 100,000.
- Python logs are stored at `%APPDATA%\TuranOtoYardim\turanoto.log`; they do
  not contain tokens or ticket/character IDs.

## Modules

Python: `turanoto/bridge`, `ticket`, `character`, `booster`, `manual`, `core`,
and `ui`. Vencord: `bridge`, `ticket`, `character`, `config`, and `utils`.
