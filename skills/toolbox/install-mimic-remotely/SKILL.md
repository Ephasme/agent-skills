---
name: install-mimic-remotely
description: >-
  Installs and configures Mimic (Les-Sherpas' Menu Bar Claude gateway) on another person's Mac
  over SSH, including Macs reachable only through a Tailscale SOCKS proxy. Covers the private
  Homebrew tap and cask, launching the app, driving proxyd's local control API, importing the
  Mac user's existing Claude Code OAuth credential from the login keychain without printing it,
  starting the proxy, installing and enabling rtk-proxy compression, turning on auto routing,
  and connecting local clients: omp models.yml, the omp status-bar extension, Claude Code in
  VS Code, OpenCode and Copilot Chat. Use when asked to install Mimic on a colleague's or fleet
  Mac, import Claude Code credentials into Mimic, start or stop the Mimic proxy, enable rtk or
  headroom compression, enable auto routing, or wire a coding client to Mimic. Triggers: install
  mimic, put my Anthropic credentials into Mimic, start the proxy, rtk-proxy, auto routing,
  connect claude code in vscode, omp status bar, arm an OpenRouter fallback.
compatibility: >-
  Subject: Mimic 1.6.x (cask les-sherpas/tap/mimic, arm64, macOS 26+), proxyd control API and
  rtk-proxy 1.3.0, Mimic's client connectors (omp, OpenCode, Claude Code VS Code, Copilot
  Chat) and OpenRouter's provisioning API. Behaviour verified end to end on 2026-12-04 against a
  remote Mac running macOS 26.5.2 /
  arm64. The control API is unversioned and internal: try the likely method and read the
  405/422 error text when a route or body shape is rejected.
---

# Install Mimic remotely

Mimic is a Menu Bar app (`LSUIElement`) wrapping two binaries: `Mimic` (Swift UI) and `proxyd`
(Rust gateway). There is no CLI for accounts or settings; everything goes through the local
HTTP control API whose port and bearer token live in `control.json`. The hard parts are not the
install — they are (a) reaching a Mac that is only on the tailnet, (b) getting an Anthropic
account into proxyd when the only credential is locked in the login keychain, and (c) verifying
each step, because the menu bar UI cannot be inspected over SSH.

Placeholders in angle brackets (`<alias>`, `<node>`, `<ip>`, `<remote-user>`, `<tap-owner>`) are
values to substitute, not shell syntax. All commands below run from your machine unless
prefixed with `ssh <alias>`.

## 0. Preconditions

- `ssh <target> 'sw_vers -productVersion; uname -m'` → macOS ≥ 26, `arm64`.
- Homebrew present at `/opt/homebrew/bin/brew`.
- Write access to the Mac as the user who owns the Claude Code login.
- If the Mac is on a tailnet you only reach through a SOCKS proxy, set `--proxy` host below.

## 1. Reach the Mac

Find the node, its MagicDNS name, and whether its login keychain user matches `ssh`:

```bash
tailscale status | grep -i '<name>'
tailscale --socket=<tailscaled.sock> status --json \
  | jq -r '.Peer[] | select(.HostName=="<node>") | .DNSName'
nc -zv -w 5 -X 5 -x 127.0.0.1:1057 <node>.nodes.example.com 22
```

Add a scoped host entry (SOCKS proxy needed when the daemon runs with `--tun=userspace-networking`):

```sshconfig
Host <alias> <node> <node>.nodes.example.com
  HostName <node>.nodes.example.com
  User <remote-user>
  IdentityFile ~/.ssh/id_ed25519_work
  IdentitiesOnly yes
  ProxyCommand nc -X 5 -x 127.0.0.1:1057 %h %p
```

Trust the host name with the fingerprint already known for its IP, then verify:

```bash
grep '^<ip> ssh-ed25519 ' ~/.ssh/known_hosts \
  | sed 's/^<ip> /<node>.nodes.example.com /' >> ~/.ssh/known_hosts
ssh -o BatchMode=yes <alias> 'hostname; whoami'
```

`hostname` gives the Mac name (`MacBook-Pro-2.local`), `whoami` the local account
(`jonathanlessherpas`); the two differ, and the local account is what keychain queries need.

## 2. Install Mimic

The tap is private, so use SSH for the tap and a GitHub token for the release asset:

```bash
ssh <alias> 'export PATH="/opt/homebrew/bin:$PATH"
  brew tap les-sherpas/tap git@github.com:Les-Sherpas/homebrew-tap.git
  brew install --cask les-sherpas/tap/mimic'
```

The cask downloads `Mimic-<version>.zip` from `Les-Sherpas/homebrew-tap` releases through a
GitHub-release-asset download strategy, so it needs `HOMEBREW_GITHUB_API_TOKEN` — or gh
credentials — for a user who can read that private repo. The variable is
`HOMEBREW_GITHUB_API_TOKEN`; there is no `HOMEBREW_ACCESS_TOKEN`. Mint it from the account that
owns the tap and append it to the remote shell config:

```bash
TOKEN="$(gh auth token -u '<tap-owner>')"
printf '\nexport HOMEBREW_GITHUB_API_TOKEN=%q\n' "$TOKEN" \
  | ssh <alias> 'cat >> ~/.zshrc && chmod 600 ~/.zshrc'
```

`brew install` from a non-login shell does not load `.zshrc`; run it through `zsh -ic` so the
token is present:

```bash
ssh <alias> 'zsh -ic "export PATH=\"/opt/homebrew/bin:\$PATH\"; brew install --cask les-sherpas/tap/mimic"'
```

Launch and confirm both processes:

```bash
ssh <alias> 'open -a /Applications/Mimic.app; sleep 2; pgrep -fl -i "Mimic|proxyd"'
```

## 3. Drive proxyd's control API

State directory: `~/Library/Application Support/SherpasProxy` (override with
`SHERPAS_PROXY_HOME`). `control.json` holds `{"port":…,"token":…}`; every call needs
`Authorization: Bearer <token>`.

```bash
ssh <alias> 'bash -s' <<'EOS'
D="$HOME/Library/Application Support/SherpasProxy"
TOKEN=$(python3 -c "import json;print(json.load(open('$D/control.json'))['token'])")
PORT=$(python3 -c "import json;print(json.load(open('$D/control.json'))['port'])")
mimic() { curl -s -m 10 -H "Authorization: Bearer $TOKEN" "$@"; }
mimic "http://127.0.0.1:$PORT/status" | python3 -m json.tool | head -n 40
EOS
```

Known routes (methods matter; wrong method → `405` with an empty body):

| Route | Method | Body |
|---|---|---|
| `/status` | GET | — (accounts, active, proxyRunning/Url, compression, autoRouter, usage) |
| `/providers` | GET, POST | POST body needs `name`; returns `id p-…`, `hasKey`, `status` |
| `/providers/{id}/key` | PUT | `{"key":"…"}` → `{"hasKey":true}` |
| `/providers/{id}/test` | POST | `{}` → `{"ok":true,"status":200}` |
| `/backup/export`, `/backup/import` | POST | `{"path":"/abs/file.json"}` |
| `/proxy/start`, `/proxy/stop` | POST | `{}` |
| `/settings/compression` | PUT | `{"tool":"off"\|"rtk"\|"headroom"}` |
| `/settings/auto-router` | PUT | `{"mode":"off"\|"shadow"\|"canary"\|"on"}` |
| `/settings/routing-strategy` | PUT | `{"strategy":"planner"\|"round-robin"}` |
| `/accounts/{id}/activate` | POST | `{}` |
| `/clients` | GET | — (`clients[]`, `ompExtension: missing\|installed`) |
| `/clients/{id}/connect`, `/clients/{id}/disconnect` | POST | `{}` |
| `/omp-extension` | PUT | `{"on":true\|false}` |
| `/settings/proxy-port` | PUT | `{"port":8787}` (restarts the proxy on that port) |
| `/usage`, `/usage/best-reset` | GET | — (empty until the proxy has served) |

There is no `POST /accounts`; accounts arrive through `/backup/import` or the OAuth flow
(`/accounts/{id}/oauth/start` → browser → `/oauth/finish` with the pasted code). The status
`apiKey` is the proxy's own `sk-local-…` key clients send as `x-api-key`; it is never forwarded
to Anthropic.

Backup schema (`mimic-backup`, version 1):

```json
{"format":"mimic-backup","version":1,"exported_at":"2026-12-04T09:39:33Z",
 "settings":{},"accounts":[{"id":"<16 hex>","label":"<email>","added_at":1796377185936,
 "access_token":"…","refresh_token":"…","expires_at":1796387786841,
 "client_id":"9d1c250a-e61b-44d9-88ed-5944d1962f5e","scope":"user:inference …"}],
 "active":"<16 hex>","provider_keys":{}}
```

Export first and read the shape rather than guessing. Import answers
`{"accountsAdded":n,"accountsUpdated":n,"accountsKept":n,...}` and replaces settings and
providers, so export before importing anything non-empty.

## 4. Get an Anthropic account in

**Check sources first.** No `sk-ant-…` API key on disk means Claude Code's OAuth grant is the
only credential. It lives in the login keychain:

```bash
ssh <alias> 'security find-generic-password -s "Claude Code-credentials"'   # metadata only
```

The payload is `{"claudeAiOauth":{accessToken, refreshToken, expiresAt, scopes,
subscriptionType, accountUuid, organizationUuid}}`.

**Why plain SSH fails:** the secret read returns `errSecInteractionNotAllowed` (OSStatus
-25308, `security` exits 36) because the SSH session's security session cannot prompt and the
login keychain is not unlocked for it. `security unlock-keychain` needs the login password;
`osascript -e 'do shell script …'` from SSH runs in the same session and fails the same way.

**Working read:** run the command in the Aqua session through LaunchServices, where the login
keychain is unlocked. Terminal via `open <file>.command` is the reliable trigger; an
`osacompile`d app may be blocked.

```bash
ssh <alias> 'bash -s' <<'EOS'
mkdir -p ~/.tmp-kc && chmod 700 ~/.tmp-kc
cat > ~/.tmp-kc/read.command <<'CMD'
#!/bin/zsh
/usr/bin/security find-generic-password -s "Claude Code-credentials" -w > "$HOME/.tmp-kc/creds.json" 2> "$HOME/.tmp-kc/err.txt"
exit 0
CMD
chmod +x ~/.tmp-kc/read.command
open ~/.tmp-kc/read.command
sleep 5
python3 -c "import json,os;d=json.load(open(os.path.expanduser('~/.tmp-kc/creds.json')));print('keys',list(d['claudeAiOauth']))" \
  || head -c 200 ~/.tmp-kc/err.txt
EOS
```

Rules: never print the secret, never copy it off the Mac, `chmod 600` anything that holds it,
and delete the temp directory as soon as the import succeeds.

**Build and import the backup on the remote Mac.** `client_id` is Claude Code's public OAuth
client; `expires_at` is epoch **milliseconds**; `scope` is the space-joined scope list; the label
can come from `GET https://api.anthropic.com/api/oauth/profile` with the access token.

```bash
ssh <alias> 'bash -s' <<'EOS'
set -e
D="$HOME/Library/Application Support/SherpasProxy"
TOKEN=$(python3 -c "import json;print(json.load(open('$D/control.json'))['token'])")
PORT=$(python3 -c "import json;print(json.load(open('$D/control.json'))['port'])")
python3 - <<'PY'
import json, os, secrets, time, urllib.request
j = json.load(open(os.path.expanduser("~/.tmp-kc/creds.json")))["claudeAiOauth"]
at, rt, exp = j["accessToken"], j["refreshToken"], int(j.get("expiresAt") or 0)
if exp and exp < 10**12: exp *= 1000
label = "Claude Code"
try:
    req = urllib.request.Request("https://api.anthropic.com/api/oauth/profile",
                                 headers={"Authorization": f"Bearer {at}"})
    with urllib.request.urlopen(req, timeout=6) as r: p = json.load(r)
    def find(o):
        if isinstance(o, dict):
            if isinstance(o.get("email"), str): return o["email"]
            for v in o.values():
                e = find(v)
                if e: return e
        elif isinstance(o, list):
            for v in o:
                e = find(v)
                if e: return e
    label = find(p) or label
except Exception:
    pass
aid = secrets.token_hex(8)
backup = {"format": "mimic-backup", "version": 1,
          "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "settings": {}, "provider_keys": {},
          "accounts": [{"id": aid, "label": label, "added_at": int(time.time() * 1000),
                        "access_token": at, "refresh_token": rt, "expires_at": exp,
                        "client_id": "9d1c250a-e61b-44d9-88ed-5944d1962f5e",
                        "scope": " ".join(j.get("scopes") or [])}],
          "active": aid}
p = "/tmp/mimic-import.json"
open(p, "w").write(json.dumps(backup)); os.chmod(p, 0o600)
print("built", aid, "label", label, "expires_in_s", int(exp/1000 - time.time()))
PY
curl -s -m 30 -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"path":"/tmp/mimic-import.json"}' "http://127.0.0.1:$PORT/backup/import"; echo
rm -f /tmp/mimic-import.json
EOS
```

Verify: `/status` shows the account id and `active` equals it, and `accounts.json` holds the
tokens. The profile call above doubles as proof the access token is live.

**Rotation risk:** Mimic and Claude Code then hold the same authorization. OAuth refresh tokens
rotate; whichever refreshes first invalidates the other's copy, so Claude Code can later demand
a fresh login ("an account works on one Mac at a time"). Prefer Mimic's own browser OAuth when
the goal is coexistence.

## 5. Start the proxy and prove traffic

```bash
ssh <alias> 'bash -s' <<'EOS'
D="$HOME/Library/Application Support/SherpasProxy"
TOKEN=$(python3 -c "import json;print(json.load(open('$D/control.json'))['token'])")
PORT=$(python3 -c "import json;print(json.load(open('$D/control.json'))['port'])")
curl -s -m 30 -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{}' \
  "http://127.0.0.1:$PORT/proxy/start"; echo
S=$(curl -s -m 10 -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:$PORT/status")
URL=$(printf '%s' "$S" | python3 -c "import json,sys;print(json.load(sys.stdin)['proxyUrl'])")
KEY=$(printf '%s' "$S" | python3 -c "import json,sys;print(json.load(sys.stdin)['apiKey'])")
curl -s -o /dev/null -w "readyz=%{http_code}\n" "$URL/readyz"
curl -s -m 60 "$URL/v1/messages" -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"claude-haiku-5-5","max_tokens":4,"messages":[{"role":"user","content":"say hi"}]}' \
  | head -c 300
EOS
```

A `200` with a `msg_…` id means the account works. `proxyUrl` is `http://127.0.0.1:<port>` and
is local-only; `proxyPort` in `/status` can read `0` while the URL is valid. A `tool_result`
message must be preceded by an assistant `tool_use` or Anthropic answers `400` — that is not a
proxy fault.

## 6. rtk-proxy compression (optional)

Mimic runs the compressor as a child process and tells you how to install it when missing:
`rtk-proxy is not installed: mkdir -p ~/.local/bin && curl -fsSL https://github.com/rtk-ai/rtk/releases/latest/download/rtk-proxy-<arch>-apple-darwin.tar.gz | tar -xz -C ~/.local/bin rtk-proxy`.
Arch is `aarch64`. There is no Homebrew formula; proxyd looks it up on
`/opt/homebrew/bin`, `/usr/local/bin`, `~/.local/bin`, `~/.cargo/bin`.

```bash
ssh <alias> 'mkdir -p ~/.local/bin &&
  curl -fsSL https://github.com/rtk-ai/rtk/releases/latest/download/rtk-proxy-aarch64-apple-darwin.tar.gz \
  | tar -xz -C ~/.local/bin rtk-proxy && chmod +x ~/.local/bin/rtk-proxy &&
  ~/.local/bin/rtk-proxy --version'
```

Activate (`POST` returns `405`; the route is `PUT` and the body field is `tool`, not
`compression`):

```bash
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"tool":"rtk"}' "http://127.0.0.1:$PORT/settings/compression"
```

Verify `/status.compression` reports `{"selected":"rtk","state":"ready"}`, `pgrep -fl rtk-proxy`
shows `rtk-proxy start --bind … --compression balanced …`, and a request carrying a large
`tool_result` logs `"compression":{"tool":"rtk","applied":true,"before":98313,"after":5391,…}`.
RTK is lossy: omitted tool-result lines are unrecoverable.

## 7. Auto routing (optional)

```bash
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"mode":"on"}' "http://127.0.0.1:$PORT/settings/auto-router"
```

`/status.autoRouter` must show `mode: on` and `embedding.state: ready` (built-in
`potion-base-8M-int8`; a non-empty `embedding_model` would select a different one). Cohorts
`routed`/`control` stay at 0 turns while the pool has one account — the router needs a second
account/provider to choose from. This is distinct from `routing-strategy`
(`planner`/`round-robin`), which picks among pooled accounts.

## 8. Connect local clients

`GET /clients` reports each connector's target file and state:

```json
{"clients":[
 {"id":"omp","name":"omp","file":"/Users/<user>/.omp/agent/models.yml",
  "state":{"state":"not-connected"},"owned":false,"literalKey":false,
  "note":"Reads the key from Mimic's local-key file. Use it as mimic/<model>."},
 {"id":"opencode","name":"OpenCode","file":"/Users/<user>/.config/opencode/opencode.jsonc",
  "state":{"state":"not-connected"},"owned":false,"literalKey":false},
 {"id":"claude-vscode","name":"Claude Code (VS Code)",
  "file":"/Users/<user>/Library/Application Support/Code/User/settings.json",
  "state":{"state":"not-connected"},"owned":false,"literalKey":true},
 {"id":"copilot","name":"Copilot Chat",
  "file":"/Users/<user>/Library/Application Support/Code/User/chatLanguageModels.json",
  "state":{"state":"not-connected"},"owned":false,"literalKey":true}],
 "ompExtension":"missing"}
```

Connect with `POST` (`PUT` answers `405`); the reply is the updated client with
`state: {"state":"connected","managed":true}` and `owned: true`. `owned` records that Mimic wrote
the entry and may remove it on disconnect; `literalKey` says the key is pasted into the file
rather than read from `local-key-<client>`.

```bash
ssh <alias> 'bash -s' <<'EOS'
D="$HOME/Library/Application Support/SherpasProxy"
TOKEN=$(python3 -c "import json;print(json.load(open('$D/control.json'))['token'])")
PORT=$(python3 -c "import json;print(json.load(open('$D/control.json'))['port'])")
for c in omp claude-vscode; do
  curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{}' \
    "http://127.0.0.1:$PORT/clients/$c/connect"; echo
done
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"on":true}' \
  "http://127.0.0.1:$PORT/omp-extension"; echo
EOS
```

**omp (`models.yml`).** Adds a `mimic` provider to `~/.omp/agent/models.yml`:
`baseUrl: http://127.0.0.1:<proxy port>`, `api: anthropic-messages`,
`apiKey: "!cat '<state>/local-key-omp'"`, and models `claude-opus-5-5`, `sonnet-5-5`,
`fable-5-2`, `haiku-5-5` plus `auto`, `auto-eco`, `auto-max` (the router aliases). A running
omp session reads this file at startup only, so restart omp.

**omp status bar.** `PUT /omp-extension {"on":true}` → `{"ompExtension":"installed"}`; it writes
`~/.omp/agent/extensions/mimic-status.ts` (not `~/.omp/extensions/`). `{"on":false}` removes it.
The extension polls `GET /status` with the bearer token from `control.json` and
`GET /requests?session=` for the model the `auto` router served; it is a status row, not a
proxy setting.

**Claude Code in VS Code.** Writes `claudeCode.environmentVariables` into the VS Code **User**
`settings.json`:

```json
[{"name":"ANTHROPIC_BASE_URL","value":"http://127.0.0.1:<port>"},
 {"name":"ANTHROPIC_AUTH_TOKEN","value":"sk-local-…"}]
```

The token equals `local-key-claude-vscode` (never `local-key`). The terminal `claude` is
unaffected, and the VS Code window needs a reload. Copilot Chat instead edits
`chatLanguageModels.json` and leaves `chat.agentHost.byokModels.enabled` to you.

**Port mismatch is the classic breakage.** Connectors are written with the *configured* proxy
port (default `8787`), while a proxy started without one binds an ephemeral port — `/status`
then shows `proxyUrl: http://127.0.0.1:55978` and `proxyPort: 0`, and every client points at a
dead `8787`. Fix the port and let Mimic restart the proxy, then verify each client's own key:

```bash
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"port":8787}' "http://127.0.0.1:$PORT/settings/proxy-port"   # -> {"port":8787,"url":"…8787"}
# then, per client key:
curl -s "$URL/v1/messages" -H "x-api-key: $(cat "$D/local-key-omp")" \
  -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
  -d '{"model":"claude-haiku-5-5","max_tokens":4,"messages":[{"role":"user","content":"say hi"}]}'
```

Expect `/readyz` 200 and a `msg_…` id per key (`local-key-omp`, `local-key-claude-vscode`), and
`/clients` back with `connected` plus `ompExtension: installed`.

## 9. OpenRouter fallback (optional)

Mimic's fallback providers serve when every pooled account is locked. `/status.fallbackReady`
reports whether one is armed; it is `false` with no provider.

**Mint a per-machine key from the management key.** Only a management (provisioning) key can
list and create keys under `/api/v1/keys`; an inference key cannot. Keep the management key in a
secret store, never in the repo, a shell profile or a transcript.

```bash
# 1Password: session token in OP_SESSION_<shorthand>, from `op signin --raw`
op account list
op item list --format=json | jq -r '.[] | select(.title|test("openrouter";"i")) | [.id,.title] | @tsv'
MGMT="$(op item get <item-id> --fields credential --reveal)"

RESP=$(curl -s -X POST https://openrouter.ai/api/v1/keys \
  -H "Authorization: Bearer $MGMT" -H "Content-Type: application/json" \
  -d '{"name":"mimic - <person>"}')
printf '%s' "$RESP" | jq '{key_len:(.key|length), data:.data}'
KEY=$(printf '%s' "$RESP" | jq -r .key)
curl -s -H "Authorization: Bearer $KEY" https://openrouter.ai/api/v1/key | jq '.data.label'
```

The response's `data` carries `hash`, `label` (`sk-or-v1-7ee…722`), `limit` and `usage`; the key
itself appears once. Name one key per machine so revocation stays surgical, and never reuse a
key across Macs.

**Read the model id from the live catalog**, because aliases move:

```bash
curl -s https://openrouter.ai/api/v1/models \
  | jq -r '.data[] | select(.id|test("deepseek")) | .id' | grep -i flash
```

`deepseek/deepseek-v4.1-flash` is the 4.1 Flash slug. `~deepseek/deepseek-flash-latest` is a
floating alias, not 4.1-specific, and no `…-v4.1-flash-latest` id exists — do not invent one.

**Register the provider.** `POST /providers` requires `name` and answers `id: p-…`,
`hasKey: false`, `status: {"state":"noKey"}`. Presets: `openrouter`, `deepseek`, `ollama`,
`groq`, `cerebras`, `google`, `custom`.

```bash
BODY='{"name":"OpenRouter","kind":"anthropic","preset":"openrouter",
 "baseUrl":"https://openrouter.ai/api","auth":"bearer","enabled":true,
 "models":{"default":"deepseek/deepseek-v4.1-flash",
           "opus":"deepseek/deepseek-v4.1-flash",
           "haiku":"deepseek/deepseek-v4.1-flash"}}'
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d "$BODY" "http://127.0.0.1:$PORT/providers"
```

A family left unmapped (`opus`, `sonnet`, `haiku`) fails when a client asks for it; map all of
them to the same model when the fallback must answer every Claude request. Then set the key and
test:

```bash
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"key":"<openrouter key>"}' "http://127.0.0.1:$PORT/providers/$PID/key"   # {"hasKey":true}
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{}' "http://127.0.0.1:$PORT/providers/$PID/test"                          # {"ok":true,"status":200}
```

**Keep the key off the ssh command line** — it would land in `ps` and shell history. Write it to
a 0600 file over stdin, read it remotely, delete it, and compare hashes instead of printing:

```bash
printf '%s' "$KEY" | ssh <alias> 'umask 077; cat > ~/.or.key'
# remote: ORKEY=$(cat ~/.or.key); PUT it; rm -f ~/.or.key
sha256sum '<local key file>'                      # equals the provider-keys value
python3 -c "import json,hashlib,os;p=os.path.expanduser('~/Library/Application Support/SherpasProxy/provider-keys.json');print(hashlib.sha256(json.load(open(p))['<provider id>'].encode()).hexdigest())"
```

Verify `/status.fallbackReady` is `true`, `/providers` shows `hasKey: true` with `status:
{"state":"ok"}`, and the OpenRouter key list holds exactly one key named `mimic - <person>`.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `security` exit 36 / `errSecInteractionNotAllowed` | read from SSH session, keychain locked there | run via `open` a `.command` in the Aqua session |
| `The specified item could not be found` from a GUI-launched helper | wrong keychain search list or item ACL | use Terminal `.command`, query with `-s` and the local account name |
| `brew install` 404 on the cask asset | no `HOMEBREW_GITHUB_API_TOKEN` / wrong account | mint token from tap owner, run brew via `zsh -ic` |
| control API `405` | wrong method (`POST` vs `PUT`) | probe with `PUT`; read the 422 text for the required field |
| `POST /accounts` empty | no such route | import a backup or run the OAuth flow |
| `/usage` empty | proxy never served or no account | check `/status.proxyRunning` and `accounts` |
| compression `state: starting` forever | `rtk-proxy` not on PATH | install to `~/.local/bin` |
| clients point at `:8787` but proxy is on `:55978` | proxy started without a configured port | `PUT /settings/proxy-port {"port":8787}`, then verify each key |
| `PUT /clients/{id}/connect` → `405` | connect is `POST` | use `POST` with `{}` |
| `~/.omp/extensions` does not exist | extension lives under the agent dir | check `~/.omp/agent/extensions/mimic-status.ts` |
| VS Code still calls api.anthropic.com | window not reloaded | reload the VS Code window |
| `POST /providers` → 422 `missing field name` | body needs `name` (and a model mapping) | send the preset fields above |
| `PUT /providers/{id}/key` → 422 `missing field key` | body must be `{"key":"…"}` | set the key after creating the provider |
| `fallbackReady: false` | no enabled provider with a key | add one and `POST …/test` |
| fallback answers `model_unsupported` | requested family not mapped | set `opus`/`sonnet`/`haiku` to the fallback id |

## Cleanup and safety

- Delete `~/.tmp-kc`, any `/tmp/mimic-import.json`, and exported backups that contain tokens;
  `shred -u` or `rm -f` immediately after the import.
- Never echo `access_token`, `refresh_token`, `apiKey`, or the control token into a transcript;
  print lengths, keys, ids, and redacted structures instead.
- Keep `control.json` and `accounts.json` readable only by the user (`drwx------` state dir).
- Do not delete `/tmp` backups before the import response confirms `accountsAdded`.
- Warn the owner before duplicating their Claude Code grant into Mimic (rotation can log them
  out) and before enabling lossy compression.
