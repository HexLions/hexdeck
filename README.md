# HexDeck

**A homelab dashboard that keeps up with the lab.** Live cards for two hundred and seventy-two services, boards that fill any screen, a roadmap for what you are building and a list of what needs doing again next month, in one place, on the desk, the phone and the wall.

[![CI](https://github.com/HexLions/hexdeck/actions/workflows/ci.yml/badge.svg)](https://github.com/HexLions/hexdeck/actions/workflows/ci.yml)
[![Container image](https://img.shields.io/badge/ghcr.io-hexlions%2Fhexdeck-2496ed?logo=docker&logoColor=white)](https://github.com/HexLions/hexdeck/pkgs/container/hexdeck)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-3aa0ff)](LICENSE)
[![Integrations](https://img.shields.io/badge/integrations-272-3aa0ff)](#the-services-it-speaks-to)
[![Release](https://img.shields.io/github/v/release/HexLions/hexdeck?color=3aa0ff&label=release)](https://github.com/HexLions/hexdeck/releases/latest)

HexDeck is a fork of [nexdeck](https://github.com/DerKezorm/nexdeck) by DerKezorm, licensed under AGPL-3.0. The fork point, the copyright notices and the list of changes are in [NOTICE.md](NOTICE.md).

![The Home board: clock, weather, Docker load, containers, what is playing, the Radarr queue, app tiles, Proxmox, Pi-hole, Uptime Kuma, the calendar, news, speedtest, NAS storage and a room temperature](docs/screenshot-overview.png)

## Why a fork

nexdeck gets the hard part right: the server asks each service in its own rhythm and
pushes what changed, so ten open tabs cost a service one request. HexDeck keeps that
engine and rebuilds what sits on top, for a lab that is run and built at the same time.

| | |
| --- | --- |
| 🖥️ **The screen is the board** | 12, 24 or 36 columns, any width, rows that stretch to fill the window |
| 🗺️ **What you build is on it** | Projects, milestones, items and their repositories, kept in HexDeck |
| 🔁 **Upkeep comes back** | Maintenance every so many days, announced like an outage |
| ⬡ **A look of its own** | Hexagons, opaque panels, four bundled themes, dark and light |
| ⚡ **Useful in minutes** | Templates, preset sizes, undo, tidy up, multi-select |
| 🌐 **Four languages** | English, German, Italian and Spanish, throughout |

## What it does

| | |
| --- | --- |
| 📡 **Live, not polled** | One request per service, pushed to every open browser |
| 🔌 **272 integrations** | [Listed in full below](#the-services-it-speaks-to), plus a JSON API card for the rest |
| 🎛️ **Actions where the data is** | Restart a container, start a VM, pause downloads, wake a machine. Destructive ones confirm; all are logged |
| 🩺 **A status page of your own** | Every reachability check in one list, with latency, uptime bars and the notices sent |
| 🔄 **One updates list** | WUD, Cup, Watchtower, the releases you follow and HexDeck itself, merged into one card |
| ⚙️ **The machine itself** | `/proc` and `/sys` read directly: processors, memory, load, sensors. No agent to install |
| 📝 **Lists, notes, an agenda** | A to-do kept on the server, a notepad on the board, a calendar that merges feeds and release dates |
| 🧭 **What runs on what, and why it broke** | Learns which service runs in which container or guest, sends one message for an outage, and gives each service a page with what happened and your runbook |
| 📈 **History for every number** | Kept and drawn behind the number, whether the adapter declared a metric or not |
| 📱 **Three screens, one arrangement** | Desk, tablet, an installable phone app, and kiosk links that cycle pages and dim at night |
| 👥 **Users, roles, sharing** | Administrators, users and guests; boards shared at view, edit or act level |
| 🔔 **Notifications** | Telegram, e-mail, Web Push, ntfy, Gotify, Discord, Slack, Apprise; quiet hours and a daily summary per channel |
| 📄 **Boards as files** | YAML export, provisioning from `data/boards/`, tiles from Docker labels |
| 📥 **Coming from Homepage or Homarr** | Paste their files: groups become pages, their services become connections and cards |
| 🔑 **Sign in your way** | Local accounts, OpenID Connect, API tokens, or no password at all on the networks you trust |

## A board is whatever you put on it

Every card is one integration's widget on a free grid: dragged, sized by hand, or set
to one of four sizes from its menu. A template is a starting point, not a mould.

`Ctrl+Z` puts the last arrangement back · *Tidy up* sorts a page into reading order ·
Shift and a click select several cards · a card's menu moves or copies it to another page or board ·
a card can stay off the phone and still show on the desk and the wall.

### Media

What is playing, what the library holds, what was asked for, what is on its way in, and what airs next. This is the *Media stack* template with the demo's invented data.

![The media board: now playing on Plex, Kodi, streams, pending requests, download speed, recently added covers, the Sonarr calendar, requests, the Sonarr and Radarr queues, the qBittorrent queue and the most watched titles](docs/screenshot-media.png)

### Infrastructure

The *Proxmox rack* template: the node and its guests, TrueNAS pools and alerts, the backup server, the UPS and the disks.

![The infrastructure board: Proxmox node load, guest counts, TrueNAS system and pools, UPS, alerts, backup datastores and tasks, and disk health](docs/screenshot-infrastructure.png)

### Home

The house that runs itself, on one board: Homebridge and its child bridges, the ESPHome devices with one behind on firmware, Node-RED, the energy of the day and its flow, the cameras' detections. This is the *Smart home* template with the demo's invented data.

![The smart home board: Homebridge, ESPHome and Node-RED running, the day's energy, the ESPHome devices with one waiting for a firmware update, the Homebridge bridges, the energy flow of the house, Frigate's detections and the Node-RED flows](docs/screenshot-smarthome.png)

### Projects and maintenance

The roadmap draws milestones as hexagons and dated items as dots on one line, the late ones red, the imminent ones yellow. A recurring item says how often it comes back. Next to it a notepad, a page of notes and the releases of the tools you run.

![The projects board: a roadmap with milestones and recurring maintenance, a notepad, a read-me card and the latest releases](docs/screenshot-projects.png)

### Drawings

A heading splits a page into sections. The status page can be drawn as strips, one wide bar of availability per service. A card that carries a traffic pair, like UniFi or a FRITZ!Box, can show it mirrored on one axis, in above and out below. Proxmox and UniFi draw a map of what hangs on what, evcc where the power goes round the house, Tautulli thirteen weeks of plays as squares. A group holds cards side by side and folds away; a tabs card shows several in one.

![A page of drawings: a heading, the status page as strips, UniFi and FRITZ!Box traffic mirrored in and out, the energy flow of a house, a UniFi network map, a Proxmox cluster map and a heatmap of plays per day](docs/screenshot-drawings.png)

### The machine and its updates

The host card reads the machine HexDeck runs on, with no agent. Next to it every card that is yellow or red with its reason, one list of updates merged from WUD, Cup, Watchtower and the releases you follow, and the status page with its uptime bars.

![A system page: the host card with processor, memory, load, temperature, disk and uptime, the problems on the board, the merged updates list, the status page as strips and the container updates](docs/screenshot-system.png)

### Themes

The same *Network* board in Nord, and in Gruvbox's light side. Themes are chosen under System › Appearance and apply to everyone; each account still picks dark or light.

![The network board in the Nord theme: UniFi summary, OPNsense, speedtest, AdGuard protection, devices, findings, gateways, Tailscale, certificates, top blocked domains and the speed history](docs/screenshot-theme-nord.png)

![The same board in the Gruvbox theme, light](docs/screenshot-theme-gruvbox.png)

### Templates

Settings › Boards › *Start from a template*. Each placeholder is mapped to one of your connections of that kind; the first one is picked for you.

![The template picker: seven tiles, from the homelab overview and the media stack to the smart home and 3D printing](docs/screenshot-templates.png)

### On the wall

A kiosk link opens one board without a sign-in, read-only unless you say otherwise. It cycles through the pages and dims at night. The token is handed in once at the door and never rides in an address afterwards.

![The Home board as a kiosk display, without the top bar and without a sign-in](docs/screenshot-kiosk.png)

## Quick start

```bash
mkdir HexDeck && cd HexDeck
curl -fsSL https://raw.githubusercontent.com/HexLions/hexdeck/main/docker-compose.yml -o docker-compose.yml
docker compose up -d
```

The compose file takes `ghcr.io/hexlions/hexdeck:latest`, which is the newest release; `:main` follows the main branch instead, and a version such as `:0.24.0` stays where it is. [What changed in each release](CHANGELOG.md).

Open `http://your-host:5175`. The first start creates the administrator and offers a demo board with invented, moving data, so you can look around before connecting anything. When you are done looking, *Leave demo mode* on the banner takes the demo's connections, cards and board away in one go, and what you built on real connections stays. For a dashboard at home that should not ask for a password at all, make a guest account and, under System › Sign-in providers, sign browsers on your network in as it by themselves; the password is then only for changing things.

Mount `/var/run/docker.sock` (already in the compose file) to see this host's containers, act on them and follow their logs. On Synology the same socket serves Container Manager.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `HEXDECK_SECRET_KEY` | generated into `/data/secret.key` | Encrypts stored API keys and signs sessions. Set it once and keep it. |
| `HEXDECK_SECRET_KEY_PREVIOUS` | empty | The key before a change. On the next start every stored API key moves to the new key; remove it afterwards. See [Changing the secret key](docs/operating.md#changing-the-secret-key). |
| `HEXDECK_SECRET_KEY_FILE` | empty | A file holding the key instead, such as a Docker secret (`/run/secrets/hexdeck_key`). Not together with `HEXDECK_SECRET_KEY`. |
| `HEXDECK_SECRET_KEY_PREVIOUS_FILE` | empty | The same for the previous key. |
| `HEXDECK_PUBLIC_URL` | empty | How browsers reach HexDeck. Needed for OpenID Connect and Web Push. |
| `HEXDECK_DEMO` | `0` | Start every widget with invented data. |
| `HEXDECK_LOG_LEVEL` | `INFO` | `DEBUG` logs every adapter request. |
| `HEXDECK_ALLOW_LOOPBACK_TARGETS` | `0` | Let notification channels, Web Push, RSS cards and reachability checks call `127.0.0.1`. Connections an administrator made are never affected. |
| `HEXDECK_UPLOAD_QUOTA_MB` | `200` | What one account may leave lying in `/data/uploads`. `0` means no ceiling. |
| `HEXDECK_KEEP_ACTION_LOG_DAYS` | `90` | How long the record of who pressed what is kept. `0` keeps it forever. |
| `HEXDECK_KEEP_NOTICES_DAYS` | `90` | How long messages in the notice centre are kept. |
| `HEXDECK_KEEP_OUTAGES_DAYS` | `365` | How long finished outages are kept, and maintenance that is over. A running one is never swept. |
| `HEXDECK_KEEP_EVENTS_DAYS` | `365` | How long the lines of the chronicle are kept. |
| `PUID`, `PGID` | `1000` | Owner of the files in the data volume. |
| `DOCKER_GID` | detected | Group of the mounted Docker socket, when detection fails. |

Rarely needed, but real:

| Variable | Default | Purpose |
|---|---|---|
| `HEXDECK_DATA_DIR` | `/data` | Where the database, the key file, uploads and caches live. |
| `HEXDECK_STATIC_DIR` | set in the image | The built frontend. Empty means the API only. |
| `HEXDECK_COOKIE_SECURE` | `auto` | `auto` sets the Secure flag when the request came over HTTPS; `always` and `never` force it. |
| `HEXDECK_SESSION_DAYS` | `30` | Days a browser stays signed in without activity. |
| `HEXDECK_BCRYPT_ROUNDS` | `12` | Cost of a password hash. Lower is faster and weaker. |
| `HEXDECK_DB_POOL_SIZE` | `20` | Database connections held open. |
| `HEXDECK_DB_MAX_OVERFLOW` | `20` | How many more may be opened under load. |
| `HEXDECK_REQUEST_THREADS` | `24` | Worker threads for synchronous routes. Keep it below the two above added together. |
| `HEXDECK_HISTORY_RAW_HOURS` | `1` | How long raw samples are kept before they become minute averages. |
| `HEXDECK_HISTORY_MINUTE_HOURS` | `24` | How long those minute averages are kept. |
| `HEXDECK_HISTORY_HOUR_DAYS` | `90` | How long hour rows are kept: what charts of 7 and 30 days and the forecasts read. |
| `HEXDECK_HISTORY_DAY_DAYS` | `730` | How long day rows are kept: a chart of a year. |
| `HEXDECK_LOG_HISTORY_HOURS` | `6` | How long container log lines are kept. |
| `HEXDECK_HEALTH_INTERVAL_SECONDS` | `30` | Default interval for reachability checks. |
| `HEXDECK_OUTAGE_THRESHOLD_SECONDS` | `120` | How long a service must be down before an outage is announced. |
| `HEXDECK_ICON_CACHE_DAYS` | `30` | How long a fetched logo is kept. |
| `HEXDECK_UPDATE_CHECK` | `0` | Ask GitHub whether a newer HexDeck exists. Off by default: it is an outbound call. |
| `HEXDECK_TRUSTED_PROXIES` | empty | Reverse proxies whose `X-Forwarded-For` is believed, as addresses or networks, comma separated. The automatic sign-in on trusted networks, the count of failed sign-ins and the action log read the client's address through it; without it the header is ignored, since anybody could send one. |
| `HEXDECK_CORS_ORIGINS` | empty | Origins allowed to call the API from a browser. `*` is refused at start-up, because with credentials it would let any site act as the signed-in user. |
| `HEXDECK_BACKUP_EVERY_HOURS` | `24` | How often a snapshot is written by itself. `0` switches it off. |
| `HEXDECK_BACKUP_COPY_DIR` | empty | A folder off the data volume, such as a mounted NAS share, where every scheduled snapshot and every backup made by hand also goes as an encrypted archive. See [Copies off the machine](docs/operating.md#copies-off-the-machine). |
| `HEXDECK_BACKUP_COPY_PASSWORD` | empty | The password of those archives. Without it nothing is copied. |
| `HEXDECK_BACKUP_COPY_PASSWORD_FILE` | empty | The same from a file, such as a Docker secret. |
| `HEXDECK_BACKUP_COPY_KEEP` | `14` | How many copies stay in that folder; older ones HexDeck wrote are deleted. |
| `HEXDECK_METRICS_TOKEN` | empty | Switches on `/api/metrics` for Prometheus, for requests that send this as a bearer token. See [Prometheus](docs/operating.md#prometheus). |
| `HEXDECK_METRICS_TOKEN_FILE` | empty | The same from a file, such as a Docker secret. |

A guard test keeps this table in step with the settings in the code.

### Reverse proxy

HexDeck speaks plain HTTP on port 8000 and trusts `X-Forwarded-Proto` for its cookies. Server-Sent Events need a proxy that does not buffer: for nginx, `proxy_buffering off;` on the location; Traefik and Caddy need nothing. Examples for all three: [Behind a reverse proxy](docs/reverse-proxy.md).

### Two things to decide before the first start

**`HEXDECK_SECRET_KEY` encrypts every stored API key.** Set it yourself on the first start, to a random value of 32 characters or more (`openssl rand -base64 48`), and keep it somewhere safe. HexDeck refuses to start with an example value such as `change-me`. To keep it out of the compose file, put it in a Docker secret and point `HEXDECK_SECRET_KEY_FILE` at it. Left empty, HexDeck generates one into `/data/secret.key`; lose that file and every connection has to be entered again. Backups leave the key out on purpose, so a restore on another machine needs the same variable.

**A writable Docker socket is root on the host.** Whoever can act on a board that has Docker cards can start, stop and read the logs of any container, which is a step from root on the machine. Mount the socket only if you want those buttons. To see states and logs without handing over the socket, run a read-only proxy such as `tecnativa/docker-socket-proxy` next to HexDeck and point the Docker connection at `tcp://socket-proxy:2375`; with `CONTAINERS=1` and nothing else enabled, the cards show but the buttons refuse.

### TrueNAS SCALE

Install HexDeck as a Custom App (Apps → Discover Apps → Install via YAML) with this compose:

```yaml
services:
  hexdeck:
    image: ghcr.io/hexlions/hexdeck:latest
    container_name: hexdeck
    restart: unless-stopped
    ports:
      - "5175:8000"
    volumes:
      - /mnt/POOL/apps/hexdeck/data:/data
      - /var/run/docker.sock:/var/run/docker.sock
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
    environment:
      - HEXDECK_SECRET_KEY=change-me
      - HEXDECK_PUBLIC_URL=http://truenas.lan:5175
      - PUID=1000
      - PGID=1000
```

- Replace `change-me` with the output of `openssl rand -base64 48` before the first start; HexDeck does not start with it.
- Paths are absolute, under `/mnt/<pool>/…`; make the dataset first, or Docker creates the directory as root and `PUID`/`PGID` fix its ownership on the first start.
- `PUID`/`PGID` are the owner of the files in the data volume; use the user that owns the dataset.
- `/host/proc` and `/host/sys` are what the **Host card** reads; they are read-only views of what the kernel already publishes. Leave them out and the card shows the container's own processors and memory, with a line on the card saying so.
- The Docker socket's group is detected at start. When that fails (the log says so), set `DOCKER_GID` to the group id of `/var/run/docker.sock` on the host, or leave the socket out.
- `:latest` is the newest release, `:0.24.0` that one release for good, and `:main` every build of the main branch. A release is built for amd64 and arm64; `:main` for amd64 only.

For the **TrueNAS card itself**, use `https://` and an API key **linked to a user** with the Read-Only Administrator role, not a full administrator's. Over https HexDeck speaks the current JSON-RPC API, which is what TrueNAS 25.04 and later expect; the old REST API is not called at all where the current one exists, because TrueNAS 25.10 counts every call to it in a deprecation alert on the NAS and TrueNAS 26 removes it. Behind a reverse proxy, the proxy has to pass WebSockets on.

## The services it speaks to

**Hosts and containers.** Docker, Kubernetes, Proxmox VE, ProxMenux, Proxmox Backup Server, Kopia, Duplicati, UrBackup, Portainer, Nomad, Consul, PiKVM, Vault, NATS, Cup, container registries, Coolify, Gitea, Forgejo, GitLab, Semaphore UI, Jenkins, Woodpecker CI, Cronicle, Pi-PaaS, Meilisearch, Elasticsearch, Synology DSM, Unraid, QNAP, RackTemp, TrueNAS, Garage, MinIO, Glances, dashdot, Beszel, Prometheus, InfluxDB, Grafana, GoatCounter, Umami, Matomo, Plausible, Alertmanager, Scrutiny, UPS through PeaNUT, UPS straight from NUT (TrueNAS's UPS service), UPS through apcupsd, Wake-on-LAN, Backrest, Zerobyte, rclone, Stash, xTeVe, HDHomeRun, Your Spotify, Komodo, Netdata, Pulse, Ollama, llama.cpp, Open WebUI, Watchtower, ArchiveTeam Warrior, What's Up Docker, Zabbix, Checkmk, Icinga, Arcane, Dockhand, PatchMon, nextrmnl.

**Network.** Your public address, UniFi, TP-Link Omada, MikroTik, FRITZ!Box, OpenWrt, OPNsense, pfSense, FortiGate, Traefik, Caddy, HAProxy, NGINX, Nginx Proxy Manager, nginx ignition, Pi-hole, AdGuard Home, Technitium, NextDNS, Tailscale, Headscale, Cloudflare, NetBird, wg-easy, NetBox, LibreNMS, Gluetun, authentik, Keycloak, Matrix Synapse, CrowdSec, Wazuh, Maltrail, mailcow, Stalwart, Shlink, Speedtest Tracker, MySpeed, nexpulse, Uptime Kuma, Healthchecks, UptimeRobot, ChangeDetection.io, n8n, Blocky, Gatus, NetAlertX, Pocket ID, Pangolin, SNMP.

**Media.** Plex, Jellyfin, Emby, Silo, Tautulli, Jellystat, Radarr, Sonarr, Medusa, Lidarr, Readarr, Prowlarr, Jackett, slskd, autobrr, Bazarr, SABnzbd, NZBGet, qBittorrent, Transmission, Deluge, Flood, pyLoad, aria2, Seerr, Overseerr, Jellyseerr, Ombi, Nexview, Maintainerr, Reclaimerr, Tdarr, M3U Editor, Unmanic, FileFlows, RomM, Sportarr, Tube Archivist, PeerTube, Minecraft, AMP, Pterodactyl, NeutArr, Tracearr, ReadMeABook, nexbeat, nexcrate, Qui, Real-Debrid, rTorrent.

**Home and files.** Home Assistant, openHAB, Homebridge, ESPHome, Bambu Lab, Bambuddy, Node-RED, Frigate, Reolink, Dahua, evcc, OpenDTU, Fronius, Shelly, Tasmota, Traccar, Anchor, Immich, Piwigo, Nextcloud, Seafile, Syncthing, Syncthing Relay, SFTPGo, Paperless-ngx, Papra, Firefly III, Actual Budget, Mealie, Grocy, KitchenOwl, Vikunja, Planka, Kanboard, Joplin Server, NocoDB, Outline, Kimai, Dawarich, wger, Audiobookshelf, Navidrome, Komga, Kavita, Calibre-Web, BookOrbit, Ghostfolio, Homebox, Snipe-IT, PhotoPrism, Tandoor Recipes, Wallos, FileBrowser Quantum, openmediavault, OctoPrint, Spoolman, LubeLogger, Moonraker (Klipper), nexlore, nexcanvas, nexbrand, nexpaper, nexdiary, nextasks, nexnotes.

**Feeds, weather and messages.** Hacker News, INGV earthquakes, Protezione Civile, Solar forecast, YouTube, GitHub releases, share prices, Twitch, Owncast, Steam, RSS, Miniflux, Ghost, Mastodon, Lemmy, Karakeep, Linkwarden, Readeck, Memos, Trilium Notes, Wiki.js, BookStack, iCal, Weather, ntfy, Gotify, nexmail, FreshRSS, Linkding, IMAP, Mailpit, nexsift.

Adapters that have not been confirmed against a live instance yet carry a *beta* badge in the interface. If one misbehaves, please open an issue with the service's version.

## What this fork changes

Forked from nexdeck 0.15.0, and still following it: what upstream has done up to
its 1.5.0 is taken over where it fits, its adapters and its larger features
alike (needs attention and maintenance, the chronicle, history and forecasts,
the inventory). What was taken and what was left is in [NOTICE.md](NOTICE.md),
release by release in [CHANGELOG.md](CHANGELOG.md).

### Integrations added

| | | |
| :--: | :--: | :--: |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/minecraft.svg" width="26" height="26" alt=""><br>**Minecraft**<br><sub>Players, slots, version, MOTD.<br>Java and Bedrock, no plugin</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/amp.png" width="26" height="26" alt=""><br>**AMP**<br><sub>Game server instances.<br>Start, stop, restart</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/steam.svg" width="26" height="26" alt=""><br>**Steam**<br><sub>What is being played,<br>the fortnight, the library</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/kubernetes.svg" width="26" height="26" alt=""><br>**Kubernetes**<br><sub>Nodes, pods, deployments.<br>Usage via metrics-server</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/openwrt.svg" width="26" height="26" alt=""><br>**OpenWrt**<br><sub>Load, memory, WAN,<br>stations per radio</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/elasticsearch.svg" width="26" height="26" alt=""><br>**Elasticsearch**<br><sub>Cluster colour, shards,<br>indices. Also OpenSearch</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/urbackup.png" width="26" height="26" alt=""><br>**UrBackup**<br><sub>Last backup per client,<br>who has fallen behind</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/shelly.svg" width="26" height="26" alt=""><br>**Shelly**<br><sub>Power, energy, temperature.<br>Switch a relay</sub> | <img src="docs/icons/public-address.svg" width="26" height="26" alt=""><br>**Public address**<br><sub>The address your line shows,<br>and when it changed</sub> |
| <img src="https://cdn.jsdelivr.net/gh/selfhst/icons/svg/proxmenux.svg" width="26" height="26" alt=""><br>**ProxMenux**<br><sub>Proxmox health checks,<br>disks, sensors, guests</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/netbird.svg" width="26" height="26" alt=""><br>**NetBird**<br><sub>Peers, expired logins,<br>setup keys</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/gitlab.svg" width="26" height="26" alt=""><br>**GitLab**<br><sub>Pipelines, merge requests,<br>open issues</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/alertmanager.svg" width="26" height="26" alt=""><br>**Alertmanager**<br><sub>Firing alerts, worst first,<br>silences</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/cloudflare.svg" width="26" height="26" alt=""><br>**Cloudflare**<br><sub>Tunnels, zones,<br>a day of traffic</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/caddy.svg" width="26" height="26" alt=""><br>**Caddy**<br><sub>Sites, what answers each,<br>upstream failures</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/memos.svg" width="26" height="26" alt=""><br>**Memos**<br><sub>Latest memos, tags,<br>tasks still open</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/mastodon.svg" width="26" height="26" alt=""><br>**Mastodon**<br><sub>Your server, your account,<br>notifications</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/spoolman.svg" width="26" height="26" alt=""><br>**Spoolman**<br><sub>Filament left per spool,<br>what runs out next</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/klipper.svg" width="26" height="26" alt=""><br>**Moonraker**<br><sub>Klipper: the job, layer,<br>time left, history</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/uptimerobot.svg" width="26" height="26" alt=""><br>**UptimeRobot**<br><sub>Monitors, last day's uptime,<br>open incidents</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/jackett.svg" width="26" height="26" alt=""><br>**Jackett**<br><sub>Indexers, which fail<br>and why</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/slskd.svg" width="26" height="26" alt=""><br>**slskd**<br><sub>Soulseek: online, shares,<br>downloads</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/ombi.svg" width="26" height="26" alt=""><br>**Ombi**<br><sub>Pending requests, latest,<br>open issues</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/homebridge.svg" width="26" height="26" alt=""><br>**Homebridge**<br><sub>Running, child bridges,<br>plugin updates</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/pyload.svg" width="26" height="26" alt=""><br>**pyLoad**<br><sub>Speed, downloads,<br>failed links</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/trilium.svg" width="26" height="26" alt=""><br>**Trilium Notes**<br><sub>Counts, notes changed<br>last, a search</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/lubelogger.png" width="26" height="26" alt=""><br>**LubeLogger**<br><sub>Vehicles, maintenance<br>coming due</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/myspeed.svg" width="26" height="26" alt=""><br>**MySpeed**<br><sub>Last speed test,<br>failures today</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/esphome.svg" width="26" height="26" alt=""><br>**ESPHome**<br><sub>Devices online,<br>firmware updates</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/owncast.svg" width="26" height="26" alt=""><br>**Owncast**<br><sub>Live or not,<br>viewers</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/garage.svg" width="26" height="26" alt=""><br>**Garage**<br><sub>S3 cluster health,<br>nodes, buckets</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/readeck.svg" width="26" height="26" alt=""><br>**Readeck**<br><sub>Unread, latest bookmarks,<br>failed saves</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/node-red.svg" width="26" height="26" alt=""><br>**Node-RED**<br><sub>Flows running,<br>missing node types</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/wikijs.svg" width="26" height="26" alt=""><br>**Wiki.js**<br><sub>Pages, updates,<br>changed last</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/sun.svg" width="26" height="26" alt=""><br>**OpenDTU**<br><sub>Solar power now,<br>yield, each inverter</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/tasmota.svg" width="26" height="26" alt=""><br>**Tasmota**<br><sub>Relays with a switch,<br>power, sensors</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/download.svg" width="26" height="26" alt=""><br>**aria2**<br><sub>Downloads, failures,<br>pause and resume</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/jenkins.svg" width="26" height="26" alt=""><br>**Jenkins**<br><sub>Failing jobs, queue,<br>offline agents</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/openhab.svg" width="26" height="26" alt=""><br>**openHAB**<br><sub>Things offline,<br>Items with a switch</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/fronius.svg" width="26" height="26" alt=""><br>**Fronius**<br><sub>Solar, house, grid,<br>battery, inverters</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/pterodactyl.svg" width="26" height="26" alt=""><br>**Pterodactyl**<br><sub>Game servers,<br>start and stop</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/mailcow.svg" width="26" height="26" alt=""><br>**mailcow**<br><sub>Containers, mail queue,<br>fullest mailboxes</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/bookstack.svg" width="26" height="26" alt=""><br>**BookStack**<br><sub>Shelves, books, pages,<br>changed last</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/rclone.svg" width="26" height="26" alt=""><br>**rclone**<br><sub>Copying now, speed,<br>last error</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/peertube.svg" width="26" height="26" alt=""><br>**PeerTube**<br><sub>Videos, views, storage,<br>published last</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/lemmy.svg" width="26" height="26" alt=""><br>**Lemmy**<br><sub>Active users,<br>what is hot</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/clock.svg" width="26" height="26" alt=""><br>**Cronicle**<br><sub>Failed jobs, running,<br>run an event</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/bar-chart-3.svg" width="26" height="26" alt=""><br>**GoatCounter**<br><sub>Visitors, pages,<br>referrers</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/keycloak.svg" width="26" height="26" alt=""><br>**Keycloak**<br><sub>Sessions, users,<br>failed sign-ins</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/matrix.svg" width="26" height="26" alt=""><br>**Matrix Synapse**<br><sub>Users, rooms, reports,<br>unreachable servers</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/influxdb.svg" width="26" height="26" alt=""><br>**InfluxDB**<br><sub>Health, failing tasks,<br>buckets</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/kodi.svg" width="26" height="26" alt=""><br>**Kodi**<br><sub>Now playing, pause,<br>library</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/kitchenowl.svg" width="26" height="26" alt=""><br>**KitchenOwl**<br><sub>Shopping list,<br>meal plan</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/cpu.svg" width="26" height="26" alt=""><br>**llama.cpp**<br><sub>Model, busy slots,<br>tokens per second</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/stalwart.svg" width="26" height="26" alt=""><br>**Stalwart**<br><sub>Mail queue and why,<br>accounts, domains</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/umami.svg" width="26" height="26" alt=""><br>**Umami**<br><sub>Visitors now,<br>last 24 hours</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/server.svg" width="26" height="26" alt=""><br>**SFTPGo**<br><sub>Connections, quotas,<br>banned addresses</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/package.svg" width="26" height="26" alt=""><br>**Container registry**<br><sub>Repositories, tags,<br>newest version</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/traccar.svg" width="26" height="26" alt=""><br>**Traccar**<br><sub>Trackers online,<br>last heard, battery</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/network-ups-tools.svg" width="26" height="26" alt=""><br>**UPS (NUT)**<br><sub>Charge, runtime,<br>on battery</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/woodpecker-ci.svg" width="26" height="26" alt=""><br>**Woodpecker CI**<br><sub>Running, failing repos,<br>latest pipelines</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/planka.svg" width="26" height="26" alt=""><br>**Planka**<br><sub>Overdue cards,<br>due this week</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/joplin.svg" width="26" height="26" alt=""><br>**Joplin Server**<br><sub>Last sync, items,<br>storage per account</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/nocodb.svg" width="26" height="26" alt=""><br>**NocoDB**<br><sub>Rows, bases,<br>largest tables</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/outline.svg" width="26" height="26" alt=""><br>**Outline**<br><sub>Recently changed,<br>documents, people</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/seafile.svg" width="26" height="26" alt=""><br>**Seafile**<br><sub>Space of the quota,<br>libraries</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/minio.svg" width="26" height="26" alt=""><br>**MinIO**<br><sub>Space, drives online,<br>buckets by size</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/activity.svg" width="26" height="26" alt=""><br>**INGV earthquakes**<br><sub>Latest quakes, magnitude,<br>distance</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/shield.svg" width="26" height="26" alt=""><br>**Protezione Civile**<br><sub>Today's alert,<br>by risk</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/sun.svg" width="26" height="26" alt=""><br>**Solar forecast**<br><sub>Energy today, tomorrow,<br>this week</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/bambu-lab.svg" width="26" height="26" alt=""><br>**Bambu Lab**<br><sub>Print progress, temperatures,<br>filament</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/omada.svg" width="26" height="26" alt=""><br>**TP-Link Omada**<br><sub>Devices connected,<br>clients, sites</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/camera.svg" width="26" height="26" alt=""><br>**Dahua**<br><sub>Motion, model,<br>disks</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/medusa.svg" width="26" height="26" alt=""><br>**Medusa**<br><sub>Series, missed,<br>coming up</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/hdhomerun.svg" width="26" height="26" alt=""><br>**HDHomeRun**<br><sub>Tuners in use,<br>signal, channels</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/flood.svg" width="26" height="26" alt=""><br>**Flood**<br><sub>Torrents, speed,<br>pause and resume</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/apc.svg" width="26" height="26" alt=""><br>**apcupsd**<br><sub>Charge, runtime,<br>on battery</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/checkmk.svg" width="26" height="26" alt=""><br>**Checkmk**<br><sub>Hosts and services,<br>problems</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/qnap.svg" width="26" height="26" alt=""><br>**QNAP**<br><sub>Processor, volumes,<br>disk health</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/thermometer.svg" width="26" height="26" alt=""><br>**RackTemp**<br><sub>Temperature, humidity,<br>sensors offline</sub> | <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/message-square.svg" width="26" height="26" alt=""><br>**NATS**<br><sub>Health, clients,<br>JetStream backlog</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/haproxy.svg" width="26" height="26" alt=""><br>**HAProxy**<br><sub>Backends, servers down,<br>health checks</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/nginx.svg" width="26" height="26" alt=""><br>**NGINX**<br><sub>Connections,<br>requests per second</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/consul.svg" width="26" height="26" alt=""><br>**Consul**<br><sub>Services, leader,<br>failing checks</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/server.svg" width="26" height="26" alt=""><br>**Pi-PaaS**<br><sub>Apps running, crashed,<br>restart</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/vault.svg" width="26" height="26" alt=""><br>**Vault / OpenBao**<br><sub>Sealed or not, active node,<br>secret engines</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/librenms.svg" width="26" height="26" alt=""><br>**LibreNMS**<br><sub>Devices down,<br>active alerts</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/laptop.svg" width="26" height="26" alt=""><br>**Snipe-IT**<br><sub>Assets by state, audits due,<br>stock running low</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/kanboard.svg" width="26" height="26" alt=""><br>**Kanboard**<br><sub>Open and overdue tasks,<br>a project's columns</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/plausible.svg" width="26" height="26" alt=""><br>**Plausible**<br><sub>Visitors now, today,<br>top pages</sub> |
| <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/matomo.svg" width="26" height="26" alt=""><br>**Matomo**<br><sub>Visits and visitors,<br>online now, top pages</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/icinga.svg" width="26" height="26" alt=""><br>**Icinga**<br><sub>Unhandled problems,<br>hosts and services</sub> | <img src="https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg/pikvm.svg" width="26" height="26" alt=""><br>**PiKVM**<br><sub>Host power, video,<br>virtual drive</sub> |
| <img src="https://cdn.jsdelivr.net/npm/lucide-static/icons/rss.svg" width="26" height="26" alt=""><br>**Ghost**<br><sub>Posts, members,<br>latest posts</sub> | | |

The first ten services here were confirmed against live instances on 2026-10-06 and
carry no *beta* badge; the public address card asks a public service and has no
instance to confirm. Everything from GitLab on came after them: GitLab, Alertmanager and
Cloudflare in 0.23.0, the twenty from Caddy to Wiki.js in 0.24.0, the ten from OpenDTU
to rclone in 0.28.0, the nine from PeerTube to KitchenOwl in 0.29.0. They keep their *beta*
badge until somebody has seen them answer an instance of their own. Every card they
offer is in [docs/adapters.md](docs/adapters.md).

### Integrations reworked

| Service | Change |
| --- | --- |
| TrueNAS | The current JSON-RPC API, no call to the deprecated REST one where it exists; live processor and memory use. Contributed upstream as [nexdeck#9](https://github.com/DerKezorm/nexdeck/pull/9). Since then: disks with their temperature, apps, snapshot and replication tasks, the last scrub and the update on offer; from nexdeck 0.46.0 the interfaces, services and VMs cards and notifications for a hot disk, a failed task and a waiting update |
| GitHub | Issues, pull requests with review state, workflow runs and milestones, cached with ETags |
| YouTube | A card for the channels an account follows |
| What's Up Docker, Cup, Watchtower | An `updates()` hook that feeds one merged updates card; Arcane and Dockhand feed it too, from nexdeck 0.49.0 |

### Cards that need no service

Roadmap · Project · Items · Notepad · To-do · Countdown · Timer · Key figures · Status page · Notices · Updates · Host

### The board

| | |
| --- | --- |
| Layout | 12, 24 or 36 columns per board, chosen width, rows that fit the screen |
| Arranging | Multi-select, tidy up, four preset sizes, Ctrl+Z, cards moved or copied to another page or board, cards left off the phone |
| Starting points | Seven board templates, four bundled themes, themes as JSON |
| Holders | A tabs card, a group and key figures: cards leave the grid and live inside one, which moves as one; a group folds away, key figures show each number as a tile |
| Numbers | History behind every headline number, declared metric or not |

### Operating

| | |
| --- | --- |
| Sign-in | No password on the networks you trust; a reset from the shell |
| Migrating | Import from Homepage and Homarr; leave demo mode |
| Sharing | Where a card allows it, viewers tick a to-do or write a notepad, and nothing else |
| Upkeep | Recurring maintenance items, announced once a day through the notification channels |
| Card status | System › Card status: when each card last read its service, how long it took, when it reads next, and why the last read failed |
| Version | In the account menu and under both settings navigations, with a link to the releases when a newer one is out |
| Upstream | A weekly workflow opens one issue with the commits nexdeck has and this fork does not, split into the adapters upstream owns and the files this fork has rewritten. It merges nothing. nexdeck takes no pull requests, so this goes one way: taken, and named |

### Look and language

HexDeck's own theme layer: hexagons, opaque panels, its own mark and icons. Italian
and Spanish throughout, next to English and German.

## Documentation

- [Running HexDeck: backups, restoring, updating](docs/operating.md)
- [Integrations and widgets](docs/adapters.md)
- [Docker labels](docs/labels.md)
- [Boards as files and provisioning](docs/provisioning.md)
- [Kiosk displays](docs/kiosk.md)
- [Signing in: providers, home networks, second factors](docs/sign-in.md)
- [Notifications: channels, events, quiet hours](docs/notifications.md)
- [Behind a reverse proxy: nginx, Traefik, Caddy](docs/reverse-proxy.md)
- [When something is wrong](docs/troubleshooting.md)
- [API](docs/api.md)

## Development

Backend: Python 3.13, FastAPI, SQLAlchemy, SQLite. Frontend: React 19, Vite 7, Tailwind 4.

On a machine that has nothing yet, one command does all of it and ends by
running the whole CI set, so that "set up" means "green here":

```bash
curl -fsSL https://raw.githubusercontent.com/HexLions/hexdeck/main/scripts/dev-setup.sh | bash -s -- --install
```

Read it first if you would rather: [scripts/dev-setup.sh](scripts/dev-setup.sh).
Without `--install` it touches nothing outside the repository and names the
system packages it needs instead. By hand:

```bash
# backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000

# frontend, in a second terminal
cd frontend
npm ci
npm run dev
```

The frontend on `http://localhost:5176` proxies `/api` to the backend. Tests: `python -m pytest` in `backend/`, `npm test` and `npm run e2e` in `frontend/`. The whole CI set, read from the workflow: `python tools/ci_local.py` in `backend/` (`--tag vX.Y.Z` adds the version check, `--install` the installs). The guards in `backend/tests/test_guards.py` and `frontend/src/i18n/*.test.ts` enforce English messages, complete translations, an auth decision on every address and no personal data in the repository.

### Adding an adapter

One file in `backend/app/adapters/`: declare the connection fields and the widgets, implement `test`, `fetch`, optionally `action`, and `demo`. Every widget maps onto one of thirty-five renderers, so no frontend code is needed. See [docs/adapters.md](docs/adapters.md).

## License

AGPL-3.0-or-later. See [LICENSE](LICENSE).
