# Integrations and widgets

An **integration** is one configured connection to a service: an address and
credentials. A **widget** shows one view of it on a board. Many widgets can
share one integration; the server asks the service once per widget interval
and caches identical requests for a few seconds.

Every adapter lives in one file under `backend/app/adapters/`. It declares
its connection fields, its widgets, and how to fetch, act and fake data.
The frontend never knows a service: every widget returns a `WidgetData`
that one of thirty-five renderers draws.

## Adapters in 0.12.0

| Adapter | Widgets | Actions | Credentials |
|---|---|---|---|
| Docker | containers, summary, load, logs | start, stop, restart, pause, resume | socket or TCP |
| Proxmox VE | node, guests, summary | start, shutdown, reboot | API token |
| Portainer | containers, summary | container actions | access token |
| Nomad | jobs, nodes, cluster | stop a job, scale a task group up or down | none on a cluster without ACLs, else an ACL token with node:read and namespace:read-job; the buttons need namespace:scale-job or namespace:submit-job |
| Consul | overview (services, nodes, checks passing, warning and critical, whether the servers have a leader), services (tags, instances, worst check; failing first), failing checks (node, service, first line of what the check printed) | | an ACL token in `X-Consul-Token` whose policy has `node_prefix "" { policy = "read" }` and `service_prefix "" { policy = "read" }`, or none with ACLs off; a token that may read nothing gets empty lists, not an error, and the cards say so; optionally a datacenter. Measured against Consul 2.1.0 |
| PiKVM | status | | the web login user and password, sent as the `X-KVMD-User` and `X-KVMD-Passwd` headers (with two-step login on, also the TOTP secret, whose six digits HexDeck appends to the password). Read-only: no power button, keyboard or drive change. A host that is off is grey; the card is red only when the PiKVM does not answer, and amber for under-voltage, throttling or a CPU over 80 degrees. Written from kvmd v4.250 |
| LibreNMS | overview (devices up, down, disabled and ignored; active alerts by severity; red with a device down or a critical alert), devices down (what failed and how long ago each last answered), active alerts (rule, device, severity, since) | | an API token from Settings, API Settings, API Access, sent as `X-Auth-Token`; its user decides which devices and alerts are listed, so a user without global read sees only its own. The API does not say since when a device is down: the time shown is the last poll that found it up. Disabled and ignored devices are not counted as down |
| Vault | overview (sealed or not, initialised or not, active or standby, version, cluster, HA leader, seal type, storage), secret engines (every mount with its type, `kv v2` for a versioned kv) | | the address of HashiCorp Vault or OpenBao; the overview needs no token (`/v1/sys/health`, `/v1/sys/seal-status`, `/v1/sys/leader`) and is red when the server is sealed or not initialised. The secret engines card needs a token in `X-Vault-Token` whose policy reads `sys/mounts`. A refused token cannot be told from a missing policy: both are 403 `permission denied`. Read from OpenBao's source and Vault's API documentation; not yet run against an instance |
| NATS | server (healthy or not with the reason, connections, messages in and out since the start, subscriptions, slow consumers, memory), connections (busiest first, with address, client library, subscriptions and messages; amber while the server holds bytes back for one), JetStream (each stream with messages, size and consumers, and the messages its consumers still have to take; amber from a set number or for redelivered messages) | | none; the monitoring port (`-m 8222` or `http_port`) has no sign-in of its own, so it stays inside the network; a user and password only for a reverse proxy in front of it. Measured against nats-server 2.15.3 |
| Cup | image updates, updates waiting | check now | none; Cup has no sign-in, so its port stays inside the network |
| Container registry | repositories, image | | none for public images; otherwise a user name and password (or a personal access token in the password). The registry says how on its first 401: Basic (zot, a registry behind htpasswd) gets them on every request, Bearer (ghcr.io, Docker Hub, Harbor) sends them to the token service it names and uses the token for that one scope. The repository list needs `/v2/_catalog`, which ghcr.io and Docker Hub do not offer; there the image card names its image. Paged lists are followed up to ten pages |
| Coolify | applications, deployments, status | | API token; the API has to be switched on in Coolify |
| Gitea, Forgejo | open issues or pull requests, Actions jobs, repositories | | access token with read access to repositories, issues and the user |
| GitLab | project, pipelines, merge requests | | a personal, project or group access token with read_api, sent as `PRIVATE-TOKEN`; none for a public project on GitLab.com. The project is its path, group/name, which goes into the address URL-encoded; a card can name another project than the connection's |
| Semaphore UI | last runs, automation | | API token of a user; the cards see the projects that user sees |
| Jenkins | overview, jobs | build a job (off by default, asks first) | a user name with an API token from the user's Security page, sent as HTTP Basic; with a token no CSRF crumb is needed. Jobs inside a folder are read one level deep. The button builds only a job the last answer listed, by its full name |
| Woodpecker CI | CI, repositories, latest pipelines | | a personal token (user menu, Access token) as a bearer token. The queue and the agents are for administrators; for anybody else Woodpecker says 403 and the CI card counts running pipelines from the repositories instead. The agent list carries every agent's secret, which the card never shows |
| Cronicle | overview, events | run an event (off by default, asks first) | an API key from Admin, API Keys in an `X-API-Key` header; reading needs no privilege, the button needs Run Events. Only the master server answers the API. An event's last result is its newest job in the history. Every answer is HTTP 200 and says success or failure in its `code` |
| Pi-PaaS | overview, apps | restart an app (off by default, asks first) | an API token from Settings > API tokens as a bearer token; the viewer role reads, the restart button needs the operator role; Pi-PaaS 1.2.0 or newer, not yet released. One call to `/api/summary`; an app that crashed five times in ten minutes is `crashed` and turns the card red, one that fails its health check or whose last deploy, update, restore or rollback failed turns it amber |
| Meilisearch | indexes, search | | a key of its own with stats.get, indexes.get, tasks.get and version |
| Synology DSM | system, volumes, disks, containers, vms | start, stop, restart; power on, shut down, reboot | user and password; with two-factor sign-in, HexDeck is enrolled once as a trusted device with a six-digit code (checked on DSM 6.2, not yet on DSM 7); containers and VM details through DSM's own interface calls |
| Unraid | system, array, guests | | API key (GraphQL) |
| QNAP | system, volumes, disks | | a user name and password, signed in with `POST /cgi-bin/authLogin.cgi` and the password in base64; the session then rides in the address as `sid`, as QTS reads it. An account with two-step verification cannot sign in this way. QNAP publishes no description of these pages: written from qnapstats |
| RackTemp | overview (the warmest sensor, sensors online, problems, average humidity), sensors, sensor | | none: `/metrics` is open on the LAN, as RackTemp has it. Temperature, humidity, the limits and whether each sensor is online come from there; `/api/status/<sensor>` is never used, since it wants the sensor's key in the address. HTTPS with RackTemp's own certificate |
| Nextcloud | overview, active users, free space | | serverinfo token, or an administrator account |
| TrueNAS | system, pools, alerts, disks, apps, snapshots and replication, interfaces, services (with the open SMB sessions), SMB sessions (who is connected from which machine, since when), VMs and containers; TrueNAS 25.10 does not tell the SMB sessions | | API key; use https, where a Read-Only Administrator is enough; over http only a TrueNAS before 25.04 is read, with a full administrator's key, because later versions deprecate the REST API that http is limited to. The pools show their last scrub or a running resilver; the system card names an update on offer, asked once an hour. Disks, apps and the snapshot and replication tasks need the current API, so https; they were written from TrueNAS 25.10's source and not yet run against a TrueNAS; a disk is amber from 50 °C and red at the critical temperature it reports, or at 60 °C. The interfaces, services and VMs cards come from nexdeck 0.46.0 and need the current API too; the interfaces take their traffic from the live event the system card reads anyway. A disk getting hot, a failed snapshot or replication task and a waiting update of TrueNAS or an app can be notified |
| Garage | cluster, nodes, buckets | | an admin token as Bearer, on the admin API port (3903), not the S3 port; `admin_token` from garage.toml or a token from `garage admin-token create`. Objects, bytes and free space need Garage 2.4; older 2.x shows the health alone |
| Proxmox Backup Server | datastores, host, tasks | | API token; DatastoreAudit on /datastore and Sys.Audit on /system |
| Kopia | snapshots, backups | | the server's user and password; the CSRF token of its start page is fetched and kept |
| Duplicati | backup jobs, backups | | the password of the web interface; Duplicati 2.1 or newer |
| Syncthing | folders, status | | API key |
| Syncthing Relay | relay (active sessions, connections, throughput of the last minute, traffic proxied so far, uptime) | | none; the status address of strelaysrv (`-status-srv`, port 22070), not the relay port 22067. Beta: run against strelaysrv 2.1.7, idle, nobody used the relay |
| Backrest | backup plans, backups | back up a plan now | user and password of Backrest's own sign-in, or nothing when it is switched off |
| Zerobyte | backups (every schedule with its last run, source, destination and next run, failed ones first, yellow on a warning or when the last good backup is older than the limit), backup summary (fine, failed, running, paused), repositories (state, size, snapshots) | run a schedule now | an API key from Settings > Personal > API keys, Zerobyte 0.40 or newer, sent as X-Api-Key; the key may do what its user may, and the cards only read. Beta: run against a fresh Zerobyte 0.43.2, not yet an instance in use |
| rclone | status, transfers | | the `--rc-user` and `--rc-pass` of `rclone rcd` (or rclone started with `--rc`) as HTTP Basic, or nothing with `--rc-no-auth`. Every call is a POST with a `{}` body. The counters run from the daemon's start, so an error stays counted until `core/stats-reset`; the card turns amber for errors, red only for a fatal one |
| Stash | library (scenes, images, galleries, size, length, plays; numbers only, no titles or names), tasks (what is scanning, generating or cleaning, with progress) | scan for new files, stop all tasks | an API key (Settings > Security; it needs a user name and password first), or none when Stash has no login |
| xTeVe | xTeVe status (running, version, guide source, streams and channels when xTeVe gives them), also Threadfin | update the playlists, update the guide, map the channels again | none; the API has to be switched on in xTeVe's settings, and its API token left off |
| HDHomeRun | tuners, channels | | none: the tuner asks for no password. `/discover.json` and `/lineup.json` as SiliconDust documents them; `/status.json`, one entry per tuner, is not in its guide and is read as Homepage reads it. A channel's URL is never fetched, since that tunes a tuner |
| Your Spotify | listening (tracks played today, this week and this month), played last (the latest tracks with artist and age) | | the public token from Your Spotify's settings, and the address of its server (the API); built from the server's own code and never run against an instance with listening data |
| Komodo | stacks, deployments, overview | restart a stack | API key and secret of a user, best a service user, with Read on stacks, deployments and servers and Execute on a stack to restart it; Komodo 2 |
| Netdata | raised alerts, load per node, alerts | | none; the agent's API is open, and a parent answers for every node that streams to it |
| Pulse | Pulse overview (active alerts, nodes, VMs, LXC and Docker containers, how many resources are critical or need attention), needs a look (the resources Pulse is not happy with, worst first, with the reason; Pulse 6.5 or newer), active alerts (critical first, acknowledged ones on request) | | an API token from Settings > API Access with the preset Kiosk / Monitoring, which is the scope monitoring:read alone, sent as X-API-Token; Pulse 6.0 or newer. Beta: run against a fresh Pulse 6.5.0 with one Docker agent, not yet against Proxmox |
| Ollama | loaded models, installed models, models | unload a model | none; Ollama has no sign-in, so its port stays inside the network |
| llama.cpp server | server, slots | | the `--api-key` the server was started with, as a bearer token, or nothing. `/health` answers without it, so a wrong key shows on `/props`. A 503 while the model loads is said as such. `/slots` and `/metrics` are asked only when `/props` says they are on; the speed is the counters' average since the start, because the `*_tokens_seconds` gauges reset on every read |
| Open WebUI | users, models, accounts | | API key of an administrator from Settings > Account > API keys; API keys have to be switched on in the admin settings, they are off by default |
| Watchtower | last update run | run now | API token (WATCHTOWER_HTTP_API_TOKEN), with metrics and update switched on in WATCHTOWER_HTTP_API_ENDPOINTS; the maintained fork nickfedor/watchtower |
| ArchiveTeam Warrior | warrior (its state, the project it works on, the items in hand, receiving and sending) | | none, or the user name and password of the warrior's web interface (basic authentication). The warrior has no JSON API: the state is read from the SockJS stream its own page uses, over plain HTTP polling. Beta: the idle states were measured against seesaw-kit 0.10.3 with the network cut off; a warrior at work is built from the source of seesaw-kit |
| What's Up Docker | container updates, updates waiting | update a container WUD has a Docker trigger for, check now | API token from My Profile, WUD 9 or newer; read for the cards, write for the buttons |
| Zabbix | problems, open problems | acknowledge | API token of a user with read access to the host groups; the plain User role may acknowledge |
| Checkmk | overview, problems | | a user and its secret as `Authorization: Bearer <user> <secret>`, best an automation user. Checkmk 2.4 or newer: hosts and services are listed with `POST .../collections/all` and a JSON body. A refusal is remembered for 15 minutes, since Checkmk locks a normal user after repeated failures |
| Icinga | overview (unhandled problems, hosts up and down, services OK, warning, critical and unknown), problems (hosts down and services not OK, unhandled first, the first line of what the check printed) | | an `ApiUser` from `api-users.conf` with `objects/query/Host`, `objects/query/Service` and `status/query` as HTTP Basic, on port 5665 over https ("Ignore TLS errors" is on by default: the certificate comes from Icinga's own CA); `filter-expression` as well where the `ApiListener` enforces it. A host never checked counts as down in `/v1/status/CIB`, so the overview takes hosts down from `num_hosts_problem` and leaves the pending services out of the unknown ones. Unhandled means not acknowledged, not in downtime and not on a host that is down. Written from Icinga 2 v2.16.7's source, not yet run against an instance |
| Pi-hole | summary, top blocked | pause 5 min, enable | app password (v6) |
| AdGuard Home | summary, top blocked | pause 5 min, enable | user and password |
| Public address | address | | none; one call to ipapi.co or ipwho.is, kept for an hour |
| UniFi Network | network, console, devices, findings, wlans, speed test, speed test history (the gateway's own speed tests, each internet line apart) | | API key (Network 9.0+), or a local account without two-factor |
| TP-Link Omada | network devices, devices | | a client of the controller's Open API (Settings, Platform Integration, Open API, client credentials mode). The token goes as `Authorization: AccessToken=`, not Bearer, and one that ran out earns one new one. `/api/info` names the Omada ID; Omada Cloud needs it filled in, and its free tier has no Open API. Up to ten sites, a hundred devices each. Red while a device is gone or misses its heartbeat. Not yet run against a controller |
| Speedtest Tracker | latest, history | | API token |
| MySpeed | last test, tests | | MySpeed's password in a `password` header when one is set, or nothing when its password level lets everyone read. The card turns amber when the last test falls short of the speeds set as expected in MySpeed |
| nexpulse | latest result (a running test live, a button to start one), history (speed or ping idle and under load), period summary, recent tests, latency under load (graded A+ to F) | | API key from nexpulse under Settings > API keys; a key that may only read fills every card, one with "Read and start tests" adds the button. nexpulse 0.1.1 or newer tells nexdeck which kind of key it is; on 0.1.0 the button is always shown |
| Traefik | overview, routers | | none, or basic authentication |
| Caddy | overview, sites, upstreams | | none, the admin API has no sign-in; a user name and password only behind a proxy with basic authentication. The admin API listens on localhost:2019 unless the Caddyfile says `admin 0.0.0.0:2019`, and it can rewrite the configuration, so keep it on an internal network; this adapter only sends GET. Upstreams report active requests and remembered failures, not availability |
| HAProxy | overview (sessions now, requests per second, backends up, servers down, 5xx since the start), backends (servers up out of those not in maintenance, sessions, 5xx; down first), servers (state, last health check, since when; a down backup amber, maintenance grey) | | the stats page (`stats enable`, `stats uri`) as it opens in a browser, read as CSV with `;csv` after it; the `stats auth` user and password as Basic. Never the admin forms. Measured against HAProxy 3.0.11 |
| NGINX | connections (active, reading, writing, waiting, requests per second between two readings, requests and dropped connections since the start; amber when nginx dropped connections) | | the address of the location with `stub_status` (often `/nginx_status`); no sign-in of its own, usually limited with `allow`, which answers 403 to a server not allowed; a user and password only for `auth_basic` in front of it. Measured against nginx 1.26.3 |
| Nginx Proxy Manager | proxy hosts, certificates, status | | an account; the token is fetched and kept |
| nginx ignition | status, traffic, certificates | reload, start, stop; renew a certificate | an API token, which carries the permissions of the user who made it: one that may only read fills every card, one that may write adds the buttons, which are offered only where they are the thing to press. Traffic needs the statistics switched on in nginx ignition, 2.47.0 or newer |
| OPNsense | system, gateways | | API key and secret |
| pfSense | system, interfaces | | API key of the package pfSense-pkg-RESTAPI |
| FortiGate | system (processor, memory, sessions, FortiOS version), interfaces (link, address, speed, traffic; the named ones turn the card red without a link), IPsec tunnels (by their phase 2 selectors), HA cluster (primary, configuration in sync) | | the token of a REST API administrator with a read-only profile and nexdeck under Trusted hosts, sent as a bearer token; an optional VDOM. Beta: not yet run against a FortiGate |
| MikroTik | system, interfaces | | user with the read policy; needs RouterOS 7 with the REST service on |
| FRITZ!Box | connection, line | | none; TR-064 on port 49000, the part of it that answers without credentials |
| Tailscale | devices, status | | API access token from the admin console |
| Headscale | nodes, status | | API key from `headscale apikeys create` |
| Cloudflare | tunnels, zones, traffic | | a custom API token with Zone: Zone Read, Account: Cloudflare Tunnel Read and, for the traffic card, Account Analytics Read. The account ID is taken from the first zone when it is left empty. The traffic card reads the last 24 hours from the GraphQL Analytics API; its counts are sampled estimates |
| wg-easy | WireGuard clients, VPN | | user and password; wg-easy 15 or newer |
| NetBox | devices, prefixes, inventory | | API token, read-only is enough; a v2 token is pasted whole, starting with nbt_ |
| Gluetun | tunnel | | none, or the API key if the control server has roles |
| Technitium DNS | blocking, top blocked | | API token |
| NextDNS | blocking, top blocked | | API key and the profile ID |
| authentik | status, failed sign-ins | | API token of a service account with read access |
| Keycloak | realm, failed sign-ins, sessions by client | | a confidential client of the realm with Service accounts roles on, its service account given `view-users`, `view-realm`, `view-clients` and `view-events` of realm-management; HexDeck signs in with client credentials and keeps the token while it lasts. Failed sign-ins need the realm to record events; with events off the card says so instead of showing zero |
| Matrix Synapse | server, rooms, federation | | the access token of a server admin, as a Bearer token, to `/_synapse/admin`; a reverse proxy often keeps that path from the outside, so use an address where it is open. The federation list is read by name, a thousand servers at most, as Synapse's documentation advises |
| CrowdSec | blocked addresses, blocked | | bouncer key from `cscli bouncers add`; it may read decisions and nothing else |
| Wazuh | agents (active of all, as a ring; red for a disconnected one, yellow for one that never connected), agents not reporting (disconnected first, with when each last reported), manager (daemons running; red when one has failed) | | a user of the manager's API on port 55000 with a read-only role (not the dashboard's wazuh-wui), and its password; the token is fetched and kept for 12 minutes. The API has a certificate of its own making, so Ignore TLS errors is usually needed. Alerts live in the indexer and are not read. Beta: built from the documentation of the server API, never run against a Wazuh (too heavy for the test machine) |
| mailcow | status, mail queue, mailboxes | | an API key in an `X-API-Key` header; the read-only one is enough, and HexDeck's address has to be in its allowed list unless Skip IP check is ticked. A wrong key counts as a failed login in mailcow's own fail2ban, so a card left with one can get HexDeck's address banned; the card says whether the key or the address was refused |
| Stalwart | mail server, mail queue | | an API key (`API_...`) as a bearer token, with the permissions to query and get queued messages and, for the counts, to query accounts and domains; a count the key may not read is left out. 0.16 or later: everything goes through JMAP with `urn:stalwart:jmap`, the REST management API of earlier versions is gone. A message that failed for good leaves the queue at once, so the queue shows what will be tried again, with the reason of the last try |
| Maltrail | today (events, how many high, medium and low, the last one; yellow with a high one), latest findings (trail, info, from where to where, when; everything, medium and high, or high only), days (events per day over 7, 14 or 30 days) | | a user from USERS in maltrail.conf, none when USERS is empty. It signs in like Maltrail's page: the old digest every release understands, and the PBKDF2 proof the code after 3.5 asks of an entry made with --hash-password. The shipped admin password is refused from anywhere but the server. A day's log is read whole; severity follows the regex Maltrail ships, not an own REMOTE_SEVERITY_REGEX. Up to 2.1 the days above 8 KB are Maltrail's estimates, marked with ≈. Measured on 2026-11-02 against release 1.4 and the code after 3.5 with made-up trails and queries over loopback, not against a sensor on a real network |
| Shlink | short URLs, visits | | API key from `shlink api-key:generate` |
| Blocky | blocking, top blocked | pause 5 min, enable | none; Blocky's API has no sign-in, so its HTTP port stays inside the network, and statistics.enable has to be on (Blocky 0.35 or newer) |
| Gatus | endpoints, endpoint health | | user and password of security.basic, or nothing when Gatus has no security section |
| NetAlertX | new devices, offline devices, devices | mark as known | API token from Settings > General, sent to the API port (20212); save the settings once so the token stays the same |
| Pocket ID | recent sign-ins, users | | an administrator's API key from Settings > API keys, or STATIC_API_KEY. Pocket ID 2 and 3; a key of Pocket ID 3 with chosen permissions needs `users:read` and `audit-logs:read`. Without a browser, a login code from `pocket-id one-time-access-token` opens the session that makes a key |
| Reolink | cameras, camera (snapshot or live video), findings | | user and password of a device account; HTTP or HTTPS switched on in the device's port settings |
| Dahua | camera or recorder, disks | | user and password of a device account, over HTTP Digest. Also confirmed by its integration on some Lorex and Amcrest devices. Motion is read per channel; a device that will not say is left without it, not shown as none. Disks come with state and bytes, never SMART. After a refused login the cards leave the device alone for fifteen minutes, because repeated failures lock the source address; saving the connection or testing it asks at once. Not yet run against a device |
| Frigate | cameras, detections, status | | none on port 5000, the internal API; a user and a password on port 8971, the authenticated one, and behind a proxy in front of it. A viewer is enough. The token is fetched and kept |
| Plex | now playing, library, libraries, recently added (covers), findings, server load, users and devices, top of the week, music player | scan a library; play music in the browser, make and change playlists (smart ones stay read-only) | Sign in with Plex (PIN at plex.tv fills token and server address), or the owner's token |
| Jellyfin, Emby | now playing, library, libraries, recently added (covers), findings, users and devices, top of the week, music player | scan every library (one alone does nothing on these, measured); play music in the browser, instant mixes, make and change playlists | API key |
| Silo | now playing (every stream, with posters), library (movies, series, items), libraries | scan a library, or every enabled one | an account key (`sa_…`) of an administrator from Settings > API Keys; a profile key holds no admin role. Use Silo's own address (port 8090), not its Jellyfin port 8096: that one lists only the plays of the key that asks. Beta: built from Silo's API contract before 1.0, not run against a server |
| Nexview | requests, library, instances, requests to approve | approve with target folder and profile, turn down | API key; approving needs an approver's key that may write |
| nexmail | unread mail (total and per mailbox, a mailbox whose sign-in fails is marked), latest mail (sender and subject, unread ones highlighted, each row opens the message in nexmail) | | API key from nexmail 0.17.0 or newer under Settings > API keys, with the mailboxes shared on it; the latest mail card needs the scope "Count, sender and subject" and is not offered for a key that may only count. The operator of nexmail has to allow API keys first |
| Seerr | requests, counts | approve, decline | API key |
| Overseerr, Jellyseerr | requests, counts | approve, decline | API key; same API as Seerr, listed under their own names |
| Ombi | overview, latest requests | | the API key under Settings > Configuration > General, in an `ApiKey` header. The request count answers without a key, so the connection test asks the issue count, which checks it |
| Tautulli | now playing, streams, most watched | | API key |
| RomM | platforms, recently added games, game library | | client API token with roms.read and platforms.read |
| Immich | archive, storage, users | | API key of an administrator |
| Bazarr | status, missing subtitles, recently fetched | | API key |
| Audiobookshelf | library, listening now | | API key |
| Navidrome | library, playing now | | account; the Subsonic API signs each request with a salted token |
| Komga | library, recently added | | API key, or the account on older versions |
| Kavita | library, recently added | | API key; the token is fetched once and kept |
| Calibre-Web | library, recently added | | account; it has no API, so the address of its own table view is used |
| Tdarr | queue, nodes | | optional API key |
| M3U Editor | M3U Editor overview (streams the proxy carries, viewers, bandwidth, playlists, channels, guides; amber on a failed or old sync), active streams (channel, viewers by user name, running time, bandwidth; amber on a failover source or errors), playlists (channels, groups, last sync), guides (channels, last sync), recordings (running, planned, recent) | sync, on a playlist or a guide | an API token from API Tokens; the View ability is enough. The recordings need a DVR set up for the account. Custom, merged and alias playlists are listed but synced through their sources. Viewer addresses are never shown |
| Unmanic | workers, queue | | none |
| FileFlows | status, running | | optional access token |
| Maintainerr | collections, status | | none |
| Reclaimerr | Reclaimerr overview (titles marked for deletion, space they free, next automatic deletion, protections; amber on an old sync or scan or a failed task), leaving soon (the titles that go by themselves first, nearest deadline first, then the ones marked by hand, with size, days left and an open delete request of a user), tasks (schedule, last and next run) | postpone, keep, reset the timer, protect, on a title (a title marked by hand can only be protected); run now, on a task that neither deletes nor writes to Radarr and Sonarr | an rcl_ token from Settings > Integrations. Reading needs system:read, candidates:read, media:read, protections:read, tasks:read and events:read; the buttons need candidates:manage and tasks:run, and a card says which scope it misses. Sizes are known for whole movies and series only. What users vote for deletion is not in Reclaimerr's external API |
| Jellystat | libraries, most watched | | API key |
| Radarr, Sonarr, Lidarr, Readarr | queue, status, calendar | search missing | API key |
| Medusa | library, upcoming | | API key in `X-Api-Key` (Settings > General > Interface). Its own `/api/v2`, not Sonarr's: `/stats` for the counts and `/schedule` with every `category[]` named, since without one it answers the missed episodes alone |
| Prowlarr | indexers, status | | API key |
| Jackett | overview, indexers | | the API key from the dashboard, for the Torznab list of indexers; which indexers fail and why sits behind Jackett's login, which the key does not open, so it needs the admin password, or nothing when Jackett has none. A wrong key is answered with HTTP 200 and Torznab error 100 |
| slskd | status, downloads (or uploads) | connect, clear the finished from the list | an API key listed under web > authentication > api_keys, sent as `X-API-Key` (a Bearer header is refused). Without Soulseek credentials slskd answers but is offline, and the status says so |
| autobrr | recent releases, grabbed | | API key from Settings > API keys |
| SABnzbd, NZBGet, qBittorrent, Transmission, Deluge | queue, speed | pause, resume | key or password |
| Flood | queue, speed | pause, resume | the user name and password of Flood, signed in with `POST /api/auth/authenticate` for the `jwt` cookie; nothing with `--auth none`. One adapter for rTorrent, qBittorrent, Transmission and Deluge behind it. The speeds are the sum of the torrents' own, since Flood has no total |
| pyLoad | status, downloads | pause, resume | an API key from Settings > Users, sent as `X-API-Key`, on pyLoad from 2026 on; older versions take the user name and password as basic auth instead, which newer ones refuse |
| aria2 | queue, speed | pause, resume | the `--rpc-secret`, if aria2 was started with one; it travels as the first parameter of every call, not as a header. The address is the RPC one, `/jsonrpc` is added. Failed downloads are listed with aria2's reason and not counted in the queue |
| MeTube | fetch a video, downloads, download count | fetch an address you type in, save the file to your own machine, remove, try again | none; MeTube has no login of its own, so whoever reaches it may queue and delete |
| Sportarr | upcoming, missing events, events | | API key from Settings > General > Security |
| Tube Archivist | download queue, latest videos, video archive | start downloads | API token from Settings > Application, sent as Token |
| Home Assistant | entity (with decimals), entity list, several entities as one number (sum, average, lowest, highest, count, count on), history chart of several entities | turn on/off, scenes, scripts, covers, locks | long-lived token; live over WebSocket |
| Homebridge | status, bridges, updates | | a user of the Homebridge UI without two-factor login (the UI has no API keys), or nothing when its login is off. The token is kept for the connection. Whether Homebridge runs is known only when the UI runs it under hb-service, as in the official images. The child bridges' HomeKit setup codes are never read out |
| openHAB | things, items | switch a Switch Item on or off | an API token from an administrator (Profile, Create API token) as a Bearer token, needed for the Things; the Items are readable without one while anonymous access stays on, as it is by default. The items card names Items or Groups, a Group standing for its members. The switch sends `ON` or `OFF` only to a Switch Item the card lists |
| ESPHome | overview, devices | | none, or the dashboard's user name and password as basic auth (ESPHome Device Builder). Reads `/devices` and `/ping`, which the old built-in dashboard has too, but only without a password. Online is the dashboard's own guess from mDNS and ping |
| Bambu Lab | printer, filament | | the address, serial number and access code from the printer's screen. It speaks MQTT over TLS on port 8883 with the user `bblp`, one connection per reading: everything once with `pushall`, then closed. The certificate is not verified (Bambu's own authorities, no usable host name), so the code is safe from listeners, not from someone posing as the printer on your network. Errors show as Bambu's codes, such as `0300_0100_0001_0007`, to look up on its wiki. Not yet run against a printer |
| Bambuddy | printer (idle, preparing, printing, paused, finished or failed, with the job, progress, time left, layer, nozzle, bed and chamber temperatures and the last print; red or yellow with the printer's HMS message), AMS (each slot with its filament, colour and what is left on the spool, yellow below a line; the external spool too), printers (every printer with its state and progress), print queue (what waits, in the order it starts, and what prints now) | | an API key from Settings > API Keys with the permission to read status, sent as `X-API-Key`; none while Bambuddy runs without sign-in. A key reaches only the printers of whoever made it. The cards with one printer take the first unless one is picked. Beta: built from the code of Bambuddy 1.3.2, not run against an installation |
| Node-RED | status, flows | | none, or a user of the editor when adminAuth is set; the token is asked with the scope read, which a read-only user is allowed. Missing node types are found by comparing the flows with the installed nodes, because the flow state says started even while Node-RED waits for them |
| Uptime Kuma | monitors, summary (both by name or by status page) | | API key (metrics endpoint); a status page is read without one |
| Healthchecks | checks, checks up | | API key from the project settings; the read-only one is enough, and healthchecks.io works too |
| UptimeRobot | overview, monitors, open incidents | | the read-only API key from Integrations > API, sent as Bearer to API v3; an account key would also be able to change monitors. The free plan allows ten requests a minute for the whole account. A monitor's HTTP password, headers and key are never read |
| ChangeDetection.io | recent changes, watches | check all now | API key from Settings > API |
| n8n | workflows, last runs, summary | publish, unpublish | API key from Settings > n8n API |
| dashdot | CPU (load as a gauge, busiest core), memory, storage (needs dashdot's privileged mount of the host, else it says so), network (megabits per second in and out) | | none; dashdot has no sign-in, so its port stays inside the network. Beta: run against dashdot 6.3.4, as a plain container and with the host mounted, not yet an instance in use |
| Beszel | hosts, host | | user and password |
| Glances | system, file systems, sensors | | optional password |
| Scrutiny | disks, disk health | | none |
| UPS (PeaNUT) | UPS, UPS details | | optional sign-in |
| UPS (NUT) | UPS, UPS details, UPS load | | none: reading a NUT server needs no account, only `upsmon` logs in, to command a shutdown. Talks to `upsd` on port 3493, no PeaNUT in between. On TrueNAS tick Remote Monitor in System > Services > UPS, or upsd listens only on the NAS itself; the UPS name is the service's Identifier. Red on battery, battery low, overload or forced shutdown. The power is `ups.realpower` where the UPS measures it, otherwise the load share of `ups.realpower.nominal`; an output voltage under half the input while on line (a CyberPower read 25 V) is left out; `upsd`'s own errors (unknown UPS, driver not connected, stale data) are said in words. UPS load draws `ups.load` alone over the last hour, 6 hours or day, from HexDeck's own history, which starts when the card is added |
| UPS (apcupsd) | UPS, UPS details | | none: apcupsd's network server has no sign-in. TCP 3551 while `NETSERVER` is on and `NISIP` is not 127.0.0.1; every message is a two-byte length and the text, and the answer ends with an empty one. The watts are the load share of `NOMPOWER`, since apcupsd measures none |
| Gotify | messages, message count | | client token (an application token may only write) |
| ntfy | messages | | topic, and a token for a protected one |
| Prometheus | query value, query list, several queries (up to six PromQL queries as curves on one chart over the last 30 minutes, 6 hours or 24 hours, read from `/api/v1/query_range` so the chart is full at once; each curve with its own label, colour and unit; a query with several series draws one curve each; the first curve's latest value is the big number, and its thresholds are drawn as dashed lines; a query that fails is named under the chart) | | optional basic auth |
| InfluxDB | status, tasks, buckets | | an API token (Load Data, API Tokens) that may read the organisation's buckets and tasks, as `Authorization: Token`, and the organisation's name. InfluxDB 2's API only. A task's failure shows InfluxDB's own error; the system buckets are left out |
| Alertmanager | alerts, firing alerts, silences | | none, or basic auth when its web configuration or a proxy asks for it. API v2; only the version and the cluster are read from /api/v2/status, never the configuration it carries |
| Grafana | alerts, status | | service account token; needs unified alerting, so Grafana 9.0 or newer |
| GoatCounter | visitors, pages, referrers | | a token from User, API with the permission Read statistics, as a Bearer token. GoatCounter allows 500 API requests an hour per token, so the cards keep their answer ten minutes. A referrer without a name is direct traffic |
| Umami | site, sites | | an Umami 3 API key (`umami_...`) as a bearer token, or a user name and password for `POST /api/auth/login`, whose token is signed in again once after a 401. Umami answers 401 also for a site the account may not see. Visitors right now are the sessions of the last five minutes; the rest covers the last 24 hours. Written from the source of v3.4.0, not yet run against an installation |
| Matomo | overview, pages | | a `token_auth` (Personal > Security) with view access to the website, sent in the POST body of `/index.php?module=API` and never in the URL. The overview asks `API.getBulkRequest` once for `VisitsSummary.get` (day and month) and `Live.getCounters` (last 30 minutes). A refusal is `{"result":"error"}` with HTTP 401 (200 in older versions), and a wrong token reads like a site without access. Month visitors need `enable_processing_unique_visitors_month`; a missing figure is a dash. Written from the source of 6.0.1, not yet run against an installation |
| Plausible | overview (visitors now, and today's visitors, pageviews, bounce rate and visit duration), top pages (today, by visitors) | | a Stats API key as `Authorization: Bearer`, and the domain of the site. Plausible answers the same 401 for a wrong key and for a site the key's team does not own; 402 is a locked site or a plan without the Stats API, 429 the hourly limit (600 on Plausible Business, shared by the team). "Today" is in the site's own time zone. From the source at v3.2.2, not yet run against an instance |
| JSON API | value (with up to four badges from the same answer), list; both can wrap long text | | optional bearer token |
| iCal feed | events | | feed address |
| Paperless-ngx | archive, latest documents | | API token from the user profile |
| Papra | documents (count, size, trash), latest documents (with tags), organizations | | an API key from API keys in the user menu with Read organizations and Read documents; the organization by name or ID, or the first the key can see. Beta: run against a fresh Papra, not yet one in use |
| Mealie | meal plan, shopping list, kitchen | | API token from Profile > Manage your API tokens |
| Grocy | stock to watch, pantry | | API key from Manage API keys |
| KitchenOwl | shopping list, meal plan | | a long-lived token from Settings, Sessions, as a Bearer token. A household and a list are picked by name, empty takes the first. Every installation describes its API at `/api/openapi` |
| Vikunja | due tasks, tasks | | API token with read_all for tasks and projects; the time zone for "today" is a field, because a token cannot read the user's own |
| Planka | due cards, due | | an API key in `X-Api-Key`, or a user name and password for `POST /api/access-tokens`, signed in again once after a 401. The first sign-in of an account answers 403 until its terms are accepted once in a browser; an API key skips that. Cards in a board's archive and trash lists are left out, and so is a due date ticked done. Up to ten boards are read, one request each |
| Kanboard | overview (open tasks, overdue, projects), overdue tasks (project, assignee, how long overdue), board (the columns of one project with their open tasks and limits; by project id or name) | | JSON-RPC at `/jsonrpc.php`, one batch per card, as HTTP Basic: the user `jsonrpc` with the application API token, or a user name with its personal access token. Wrong credentials answer HTTP 401. `getAllProjects` and `getOverdueTasks` need an administrator or the application token; any other user sees its own projects and the overdue tasks assigned to it. Read-only. Written from Kanboard v1.2.58's source |
| Joplin Server | sync, accounts | | the e-mail and password of an account without two-factor sign-in, which Joplin Server refuses over its API; the session from `POST /api/sessions` goes in `X-API-AUTH`, lasts 12 hours and is renewed once after a 403. The notes are never read, only when the server last saw a change and how many items it holds (counted up to 1000). The accounts card needs an administrator: `GET /api/users` hands an administrator every column, password hash included, and the card keeps only name, e-mail, storage, quota and whether the account is enabled |
| NocoDB | rows, tables | | an API token from Account settings, Tokens, in `xc-token`; a token made inside one base only reads that base. The bases from `/api/v2/meta/bases/`, their tables without the many-to-many link tables, and each table's rows from `/records/count`, one request per table, at most 40 tables, kept ten minutes |
| Outline | wiki, recently changed | | an API key (Settings, API keys, starting `ol_api_`) as `Authorization: Bearer`; every call is a POST. A key with scopes needs `documents.list`, `collections.list` and `users.list`; a missing scope is 403, a wrong key 401. The totals are exact because the card sends no `x-client-version`. `auth.info` is not called: for a user who signs in through SSO it schedules a check of that sign-in each time |
| Seafile | storage, libraries | | a Web API Auth Token (Settings, Generate) as `Authorization: Token`, or a user name and password for `POST /api2/auth-token/`, whose token does not run out and is asked for once. A wrong password is 400, not 401; an account with two-factor sign-in answers with `X-Seafile-OTP: required` and needs the token. A negative quota means no limit; the libraries are the account's own, without virtual ones and wikis |
| MinIO | storage, buckets | | the bearer token that `mc admin prometheus generate <alias>` prints, or none when MinIO runs with `MINIO_PROMETHEUS_AUTH_TYPE=public`. Reads `/minio/v2/metrics/cluster` and `/minio/v2/metrics/bucket` on the S3 address, not the admin API, which wants every request signed with the secret key. A cluster repeats its figures per node, so the highest is taken; the usage figures come from MinIO's scanner and are missing until its first pass. Red while a node or drive is offline |
| Kimai | time entries, booked time | stop a running timer | API token from Profile > API access |
| Dawarich | distance, distance by month | | API key of the account; distances follow Dawarich's hourly calculation; each card shows the unit set in Dawarich or, with its Unit option, km or mi |
| wger | weight, weigh-ins | | API key from the profile, sent as Token; each card shows the unit set in wger or, with its Unit option, kg or lb |
| Firefly III | money, subscriptions, budgets | | personal access token from Profile > OAuth |
| Actual Budget | this month (left to budget, budgeted, spent, overspent categories), accounts (balances, on and off budget), categories (spent of the budget, overspent first) | | through [actual-http-api](https://github.com/jhonderson/actual-http-api), a second container next to Actual, because Actual has no API of its own: its URL, its API_KEY and the budget's sync ID (Settings > Show advanced settings), and for an end-to-end encrypted budget its password. Reads only |
| evcc | energy, charging | | none; the state is readable without a password |
| OpenDTU | solar, inverters | | none while read-only access is on (OpenDTU's default); otherwise HTTP authentication as `admin` with the password of the web interface. An inverter that does not answer at night is shown as asleep, not as a fault; OpenDTU's own hints (radio not connected, no time, default password) colour the card |
| Fronius | solar, energy flow, inverters | | none; the local Solar API v1 of the inverter or its Datamanager, which a Gen24 needs switched on under Communication. The grid is positive while the house takes from it, the battery while it gives. A Gen24 has no energy of the day, so the card shows the total instead |
| BookOrbit | reading now, recently added, library | | user and password; BookOrbit has no API keys and allows five sign-ins a minute, so the token is kept |
| Ghostfolio | portfolio, holdings | | security token of the account from Settings > Access; it is exchanged for a JWT that lasts 180 days |
| Homebox | inventory, value by place, warranties | | API key from Profile > API Keys, on Homebox 0.26 and later; Homebox shows it only once. On 0.25 and older, which has no API keys, a user name and password. The item export is at /entities/export from 0.26 and /items/export before it, and whichever answers is remembered |
| Snipe-IT | overview (assets in all, deployed, ready to deploy, pending, archived, undeployable), audits (overdue and due, oldest first), running low (consumables, accessories, components, asset models, licenses below their minimum) | | a personal access token from the user's profile (API Tokens) as a bearer token, with `Accept: application/json` (without it a wrong token is a redirect to the login page). The user must be allowed to view assets and status labels; a 403 can also mean two-factor enrolment is required or User-Agent blocking is on. Deployed and ready to deploy are counted with `/hardware?status=` and not from the labels, because they are not labels. Errors such as a failed lookup can be HTTP 200 with `status: error`; names arrive HTML-escaped. The audit lists are empty when no audits are scheduled |
| PhotoPrism | photo library, recently added | start indexing | app password from Settings > Account > Apps and Devices; a client access token cannot list photos |
| Piwigo | gallery (photos and albums; users, tags and comments for an administrator's key), albums (photos of each album with its sub-albums, top-level or all, by count, newest photo or name), users (status and the day of the last visit) | | an API key from the profile, ID and secret, Piwigo 16.1 or newer (it reads `X-PIWIGO-API`). A key carries the rights of its user: without an administrator's key the gallery card counts the albums the key may see, and the users card is refused. Without a key Piwigo answers as a visitor. A photo linked into two albums counts twice outside an administrator's figures. Beta: built from the code of Piwigo master, not run against a gallery |
| Tandoor Recipes | meal plan, shopping list | tick an entry off | API token from Settings > API; the scope read is enough to look, ticking off needs read write |
| Wallos | next payments, subscription costs | | API key from the profile; it goes in the body of a POST, never in the address |
| Weather (Open-Meteo), RSS feeds, Calendar, Basics | current, headlines, upcoming, clock, countdown, timer, notes, bookmarks, iframe, app tile, key figures, host, updates (containers from What's Up Docker, Cup, Arcane, Dockhand and Watchtower, GitHub projects, the versions of the connected services), status, notices, to-do | | none; the host card reads /proc, and the machine's own when /proc and /sys are mounted under /host |
| AMP (CubeCoders) | servers, server, panel | start, stop or restart a server | a panel account's user name and password; AMP has no API tokens, and an account with two-factor cannot be used unattended. One server's numbers come through a login proxied by the controller |
| Pterodactyl | overview, servers | start, stop, restart a server (off by default, asks before stopping) | a client API key from Account, API Credentials (`ptlc_...`), as a Bearer token; the card sees the servers that user can reach. Each server's live state comes from its node through the panel; a node that does not answer marks that server, not the card. Buttons act only on a server the panel lists |
| Arcane | overview, environments, projects, containers, image updates | start, stop and restart a container; start, stop, redeploy and update a project; update a container to its newer image | API key from Settings > API keys; environments:list, containers:list and projects:list for the cards, images:list, volumes:list and networks:list for the overview's counts, and containers:start, containers:stop, containers:restart, projects:deploy, projects:down, projects:update and image-updates:check (image-updates:apply on Arcane 3) for the buttons; Arcane 2.14 and 3.1 |
| Dockhand | overview, environments, stacks, containers, image updates | | API token from Profile > API tokens, or nothing when Dockhand's sign-in is switched off; a token may do everything its user may, and in the free edition every user may do everything, though the cards only read; Dockhand 1.0 |
| FileBrowser Quantum | storage | | an API token with the permission api, made in FileBrowser's settings; shares are counted when the token may read them |
| SFTPGo | server, connections, quotas | | an admin API key in `X-SFTPGO-API-KEY`, for an admin with API key authentication allowed; without `view_users` or `view_defender` the server card leaves those counts out. ⚠️ A wrong key counts against HexDeck's address in SFTPGo's defender (2 points of 15), so a card left with one gets HexDeck banned within minutes, after which every call answers 403 for the ban time; the card says which it is |
| FreshRSS | feed reader, unread, unread by feed | | user name and the API password from Settings > Profile, not the sign-in password; API access allowed under Administration > Authentication |
| IMAP | unread mail, latest mail, folders | | user name and password or app password of the mailbox, over TLS, STARTTLS or, on a trusted network, unencrypted; no OAuth2, so Microsoft 365 is mostly out of reach. Reads counts and the sender, subject and date of a mail, never its text, and never marks anything as read |
| Linkding | bookmarks, recent bookmarks | | REST API token from Settings > Integrations; each account sees its own bookmarks only |
| Memos | memos, open tasks | | a personal access token from Settings > My account > Access tokens, sent as Bearer. The instance profile answers without one, so the connection test asks for a memo. Read from the OpenAPI spec of v0.31.0 |
| Anchor | notes (count, pinned, with a reminder, archived), recent notes (with their first line), reminders (in the order of the reminder's clock) | | the account's API token from Profile > API token (made with Regenerate); this is ZhFahim's Anchor, the self-hosted notes app. A reminder's time has no zone, so it is shown as written. Beta: run against Anchor 0.17.2, not yet one in use; the cards link to the server only |
| Trilium Notes | overview, notes | | an ETAPI token from Options > ETAPI, sent in `Authorization` as it is, without Bearer. The counts need Trilium 0.94 or newer; older ones show only the version. The note count includes Trilium's own help notes |
| Wiki.js | overview, pages | | a full-access API key from Administration > API Access, with the API turned on there, as Bearer. A wrong key is read as a guest's rather than refused, so the connection test asks the system info, which only an administrator gets. Wiki.js 2; the 3.0 betas are not supported |
| BookStack | overview, changed last | | an API token from the user's profile (API Tokens), as `Authorization: Token <id>:<secret>`; the user's role needs the permission Access system API. The counts and pages are what that user may see |
| Mailpit | Mailpit overview (unread, all mail, accepted and rejected since the start, database size; amber while chaos is on), latest mail (sender and subject, unread highlighted, with Mailpit's own search) | | none, or the user and password of Mailpit's own login (MP_UI_AUTH or --ui-auth-file); with a webroot the URL includes it. Reading never marks a mail as read |
| NeutArr | NeutArr overview, hunted apps | | the API key from NeutArr's User page, sent as a header; NeutArr is the continuation of Huntarr |
| nexbeat | requests (waiting, running, failed, arrived this week), library (artists and albums in Lidarr or nexcrate), requests to approve (with covers) | approve, turn down | API token from nexbeat 1.2.0 or newer under Profile > API tokens; a read-only token fills every card, approving needs an administrator's token that may write. A user's token counts only that user's requests |
| nexcrate | library (there, wanted, on its way, stuck, as a ring), downloads (progress and time left), stuck downloads (needing you first, with the buttons nexcrate offers), coming up, just arrived (posters and covers), why is it missing (nexcrate's reason per wanted title), storage, findings | try again, search again, remove and search again, clear, on a stuck download | paired from the connection sheet: nexdeck shows a code, the owner confirms it in nexcrate and the key arrives by itself; a key made in nexcrate's settings works too. Every card reads with "read"; the buttons need "operate" |
| nexlore | nexlore overview, tasks, changed last, daily note | tick a task off, capture a line into the inbox, add a line to the daily note | an API token from My account > Connections > API tokens, after the operator has switched API tokens on; Read fills the cards, Write also ticks off and captures; the daily note needs Write, because it is made from the space's template when it is missing |
| nexsift | nexsift inbox, newest lines | | an API key from Settings > API keys, after switching on Allow API keys; it may only read numbers and titles, never the text of a message |
| nexcanvas | boards (the ones changed last with a picture each, how many changed today and this week), board (one board as a picture that renews itself) | | an API token from My account > Connections, after the operator has switched on API tokens under Settings > Server > API; it only reads, and a board the token may not read answers like one that does not exist |
| nexbrand | overview (clients, those with a published version, projects), latest versions (drafts first, then the newest published ones) | | an API token from My account > Connections, after the operator has switched on API tokens; the level Read is enough; colours, fonts, logos and notes never reach a card |
| nexpaper | inbox (the oldest waiting documents, yellow by count or age), deadlines (the next 14 days), filing (documents, this week, being read) | | an API key with the scope Read from My account, after the operator has allowed API keys under Settings > API; needs the nexpaper that has `GET /api/v1/dashboard` |
| nexdiary | diary (streak, written today, entries and notes of the month), time capsule (days until the next one opens) | | an API token from My account > Connections, after the operator has switched on API tokens under Settings > API; numbers only, never a word of the diary; needs the nexdiary that has `GET /api/v1/dashboard` |
| nextasks | today in nextasks (due today, overdue, the next 7 days; red when something is overdue, yellow from five due today), due tasks (overdue first, each opening in nextasks), assigned to me (count and the first tasks, soonest due first), task list (the open tasks of one list, such as the shopping list) | | an API token from My account > Connections, after the operator has switched on API tokens under Settings > Server > API; Read is enough, and it sees only the spaces picked for it; days are the account's time zone; notes, attachments and tags never reach a card |
| nexnotes | pinned notes (title, first line and how far their checklists are, newest change first, each opening in nexnotes), a note or checklist (the open items first, "3 of 8", "+n more", the first lines of a note without a checklist; a tap ticks an item off) | tick an item off or open it again, with a token that may write and a note the account may write | an API token from Settings > Connections > API tokens (nn_api_; Read only fills the cards, Read and write also ticks off), or an older key for nexdeck (nn_deck_); both cards ask every 30 seconds and draw anew only when the note changed; while nexnotes cannot be reached the last state stays with an orange line saying since when; locked notes never leave nexnotes |
| nextrmnl | status, sessions, history, connections | | read-only API key from nextrmnl 0.3.0 or newer, with API keys switched on |
| OctoPrint | printer, print job | | application key from User Settings > Application Keys; its user needs the permission Status (groups Users or Read-only) |
| Spoolman | overview, spools | | none, Spoolman has no sign-in; a user name and password only behind a proxy with basic authentication. A spool without a known weight shows no bar and never counts as running out |
| LubeLogger | overview, reminders | | a LubeLogger user as basic auth, or nothing when its login is off. The urgency is LubeLogger's own, from the thresholds in its settings; distances are shown without a unit because the API does not give one |
| Moonraker (Klipper) | printer, print history | | none on a trusted network; otherwise Moonraker's API key, sent as `X-Api-Key`. Progress follows the slicer's M73 through display_status; layers only when the slicer sends SET_PRINT_STATS_INFO |
| openmediavault | system, file systems, disks | | admin, or a user in the group openmediavault-admin; other users may sign in but read nothing. Three wrong passwords in five minutes lock the account in openmediavault until faillock resets it, so a refused password is tried again only every 15 minutes |
| Pangolin | status, sites, resources (public with their health, private with their destination) | | Integration API key of the organization with List Sites, List Resources and List Site Resources, plus the organization ID. Self-hosted, the Integration API needs `enable_integration_api` in config.yml and a route to port 3003; Pangolin Cloud at https://api.pangolin.net |
| PatchMon | PatchMon overview, hosts, operating systems | | a key of usage type API with the scope host: get, from Settings > Integrations > Auto-Enrollment & API (a GetHomepage key is refused); the URL has to be one named in PatchMon's CORS_ORIGIN |
| Qui | Qui overview, instances | | an API key, made under Settings > API keys; one key reads every qBittorrent behind Qui |
| ReadMeABook | overview, downloading, latest requests | | API token (rmab_) of an administrator from Profile > API Tokens; a user's token is turned away from the admin figures the cards read; ReadMeABook 1.2.0 or newer |
| Real-Debrid | Real-Debrid account (premium days, end, points, active torrents against the limit), torrents (progress and state), latest downloads, data used (a bar for each of the last 7, 14 or 31 days, the total and the hoster most of it came from), hoster limits (each hoster with a limit, used against what is left, and when it resets) | | the private API token from real-debrid.com/apitoken; Real-Debrid refuses many VPN and data centre addresses, and allows 250 requests a minute for all apps on an account together |
| rTorrent | queue, speed, torrents, rTorrent overview | pause, resume | the XML-RPC address (such as :8000/RPC2 of crazymax/rtorrent-rutorrent) or the address of ruTorrent, with the web server's user and password when one is set |
| SNMP (switches and network devices) | device, ports, port traffic, findings, PoE | | SNMPv3 user with SHA and AES, read only; or an SNMPv2c community, which travels unencrypted. Any vendor, standard MIBs only (IF-MIB, EtherLike, ENTITY, POWER-ETHERNET, LLDP); never writes |
| Tracearr | Tracearr overview, violations | | the public API key from Settings > API, which starts with trr_pub_ |
| NetBird | mesh, machines, setup keys | | a personal access token from Team > Users > your account > Access tokens, sent as `Authorization: Token nbp_...` and not as Bearer. NetBird Cloud at https://api.netbird.io, or a self-hosted management server at its own address; /api/instance/version is answered by the latter only |
| ProxMenux | health, health checks, node, guests, disks | | an API token from ProxMenux Monitor's own Settings, read-only, or nothing when the monitor has no authentication. Port 8008, https with a certificate it made itself, so the TLS check usually has to be off |
| Kubernetes | cluster, nodes, pods, deployments | | a service account token with a ClusterRole of view; nothing is written. The API server's own certificate is not trusted outside the cluster, so give HexDeck its authority or switch the TLS check off. Usage needs metrics-server, and its absence is said on the card |
| OpenWrt | router, WAN, wireless | | the router's own user and password, over /ubus, which uhttpd-mod-ubus serves and LuCI installs. A stock installation lets root read everything; another user needs a read role in /etc/config/rpcd, and the wireless card needs rpcd-mod-iwinfo |
| UrBackup | clients, backups, running now | start an incremental file backup | user name and password of a local server user; the password is folded into the hash the web interface itself sends. A server with no users yet needs neither |
| Elasticsearch | cluster, indices | | an encoded API key with the cluster privileges monitor and view_index_metadata, or basic credentials, or nothing on a cluster without security. OpenSearch answers the same calls |
| Shelly | device, outputs | switch an output on or off | none on a device without authentication; a Gen 1 device takes its admin password. Gen 2 and later use digest, which is not supported yet. Local address only, never the cloud |
| Tasmota | device, sensors | switch a relay on or off | none, or the web admin password, sent as HTTP Basic for `admin` (never in the address). One `Status 0` command reads everything; a plug with two measuring channels shows their sum. Local address only |
| Traccar | trackers, devices | | a token from Settings > Preferences > Token as a bearer token, or an e-mail address and password as HTTP Basic. A wrong token is 400 with a Java stack trace, not 401. A device that stops reporting turns `unknown` after the status timeout, and one that never reported is `offline`; both count as not heard from. Speeds come in knots and are shown in km/h |
| Steam | player, recently played, library | | Web API key from steamcommunity.com/dev, plus the 64-bit id or custom profile name. The profile's game details have to be public, or Steam answers an empty list |
| Minecraft | server, players | | none; the server list ping carries no credentials. Java over TCP (25565), Bedrock over UDP (19132); Java servers before 1.7 speak an older ping that is not supported |
| Hacker News | stories | | none |
| INGV earthquakes | earthquakes, earthquakes in short | | none: INGV's FDSN event service, asked for GeoJSON. Latitude, longitude and radius narrow it to a place; empty, all of Italy and its seas. `time` comes without a zone and is UTC; no quake is 204 with an empty body. Amber from magnitude 4, red from 5 |
| Protezione Civile | alert, alert by risk | | none: the criticality bulletin of the Department of Civil Protection. Its page names the latest bulletin (read once an hour); the bulletin is two GeoJSON files on the Department's GitHub, today and tomorrow, about 5.5 MB each, read only when a new one is out. The municipality is matched by name, in Italian, against each zone's list, the worse of two zones counts; before the day's bulletin yesterday's tomorrow stands for today |
| Solar forecast | solar today, solar this week | | none: Open-Meteo's forecast, asked for the irradiance on the plane of the panels. Facing is Open-Meteo's: 0 south, -90 east, 90 west. The power is worked out from kWp, irradiance, the heat of the cell and an efficiency of 85 % unless set otherwise. A forecast, not a measurement: shade and inverter limits are not known |
| Miniflux | unread, failing feeds, feed reader | | API key from Settings > API Keys |
| Ghost | overview, latest posts | | an Admin API key (`id:secret`) of a custom integration, signed by HexDeck into a five-minute token for every minute. Counts are read with `limit=1` and a `filter` from `meta.pagination.total`; the address is the admin's, and the Content API key does not work |
| Mastodon | server, account, notifications | | none for the server card, whose answers are public; a user token with read:accounts and read:notifications for the others, from Preferences > Development > New application. This week's posts and logins are the week in progress; a server can switch that activity off |
| Lemmy | instance, hot | | none; the site's counts and the hot posts of its own communities are public. Lemmy 0.19's API v3; a post opens on this instance, though it may come from another. NSFW posts are left out |
| Karakeep | recent bookmarks, reading list | | API key from Settings > API Keys |
| Linkwarden | recent links, links | | access token from Settings > Access Tokens |
| Readeck | overview, bookmarks | | an API token from Settings > API Tokens as Bearer; the role Bookmarks: Read Only is enough. Each count is the `Total-Count` header of a filtered list of one |
| YouTube | videos, from your subscriptions | | none for the channel feeds; a YouTube Data API key for the subscriptions card, whose account must keep its subscription list public |
| GitHub releases | releases | | none; sixty requests an hour per address |
| Share prices | prices | | none |
| Twitch | live | | client ID and secret of an application at dev.twitch.tv |
| Owncast | stream | | none for whether the stream is live; the admin password, as basic auth with the user admin, for the viewers, the peak and what is being sent. Since 0.3 the viewers are no longer public |
| Kodi | now playing, library | pause, play, stop | the web server's user name and password as HTTP Basic, with Allow remote control via HTTP on (Settings, Services, Control). JSON-RPC on `/jsonrpc`; a slide show is not counted as playing |
| PeerTube | instance, published last | | none; the server stats, the version and the newest local videos are public on every instance. The counts are the instance's own videos, not the federated ones. The card turns amber while abuse reports wait for a moderator |
| Wake-on-LAN | wake | wake | none; a MAC address and a network that carries the broadcast |

Adapters marked **beta** in the interface have not been confirmed against a
live instance yet. They are built against the documented API and recorded
answers; a report with the service's version is welcome.

### JSON API: SiteWatcher as an example

[SiteWatcher](https://github.com/NikKurkov/sitewatcher) watches public
websites, and each of its status pages answers with JSON under
`/data?days=1` (or `?days=7`), with no token. Its own page is HTML, so put
the whole data address into the connection, not the page:

- **Base URL:** `https://<your-sitewatcher>/<page>/data?days=1`, for example
  `https://monitoring.kurkov.dev/demo/data?days=1`; the request path of the
  cards stays empty. With only the page's address, Test answers that the
  service did not answer with JSON.

A **value** card for all sites together:

| Field | Value |
|---|---|
| Value path | `totals.success_percent` |
| Label | `Availability, 24 h` |
| Unit | `%` |
| Decimals | `2` |
| Warn below / Alarm below | `99.5` / `98`, or what suits your sites |
| Badges | `Checks \| totals.sample_count` and `Failed \| totals.failed`, one per line |

A **list** card with one row per site:

| Field | Value |
|---|---|
| Items path | `domains` |
| Title field | `domain` |
| Subtitle field | `current_state` |
| Value field | `totals.success_percent` |

The percentage counts the checks of the whole window, so a check that failed
hours ago still lowers it while the site is up again. What the site is doing
now is `current_state` in the list, `available` while all is well.

### Texts

Everything an adapter says is English: field labels, help texts, widget names
and descriptions, and the labels of values, chips, rows and actions. The
interface translates them by their English wording from
`frontend/src/i18n/texts.de.json`; a guard in `backend/tests/test_guards.py`
fails when a new text has no German entry. Data that is not a label (names,
sizes, identifiers) passes through untouched.

A widget that draws itself from its options (clock, notes, bookmarks, embedded
page, app tile) sets `client_only=True`; the settings sheet then hides the
refresh interval. A field of type `timezone` is offered as a list of IANA
zones. `POST /api/v1/widgets/{id}/preview` runs a fetch with draft options
without saving; the settings sheet uses it for its live preview.

An app tile may follow an integration: pick one in its settings and the
tile's link and its reachability check take the integration's address on
every read, so a changed address is changed once. A link of the tile's own
still wins.

Or it follows an app of the catalog (System > Apps): `options.app_id` names
the app and `options.address` the label of the address it opens, or `auto`.
Name, icon, description, address and check then come from the app, for an
app without an adapter as well. `auto` opens the address named for home when
the browser is in a trusted network (System > Sign-in providers > No
sign-in at home, which may name networks without switching that sign-in on)
and the one for the road everywhere else, including where HexDeck cannot
tell. The check runs on the home address, since HexDeck runs at home. An export names the app and carries
it along; an import over HTTP creates no app and turns a tile whose app is
missing into a tile of its own.

A card can be enlarged but never made smaller than its `default_size`;
`min_size` is what the server uses when it has to squeeze a new widget into
a tight spot.

## Renderers

`value`, `gauge`, `stats`, `list`, `nowplaying`, `calendar`, `text`,
`bookmarks`, `iframe`, `clock`, `weather`, `feed`, `log`, `chart`, `app`, `posters`,
`counters`, `camera`, `bars`, `ring`, `timeline`, `button`, `image`, `wol`,
`search`, `ask`, `player`, `roadmap`, `project`, `items`, `meter`, `segments`: thirty-three, the keys of `RENDERER_MIN` in
`backend/app/adapters/base.py`. A fetch may pick another renderer for its data through
`meta["renderer"]`; the media library card uses that for its icon row.

Key figures (`core.figures`, renderer `figures`) hold number cards of their
page in `options.cards`, as a group or a tabs card does, and draw each as a
tile with its value, unit and colour. The picker in their settings offers
the cards drawn by `value`, `stats` or `gauge` that record a metric and are
refreshed by the server. "Yellow from" and "Red from" set `meta.level` in
every view; the dial, the LEDs, the digits and a tile read it, and a card's
settings offer the two while it is a tile. The countdown and the timer
(`countdown`, `timer`) count in the browser; a field of type `date` or `time`
is the browser's own picker. A timer's state is kept in the browser that runs
it. From nexdeck 0.48.0.

Every card drawn by `value`, `stats` or `gauge` that records at least one
metric gets the drawings of a number by itself: a dial, LED bars, seven
segments and a chart (a card drawn by `gauge` gets "The number" instead of
a dial, as the view `number`; `value` stays its dial), with "Full at" and "Empty at" for the dial and the
LEDs, the lines "Yellow from" and "Red from" (red below yellow means low
numbers are the bad ones), and the hours a chart reaches back: one, six or
twenty-four, as far as HexDeck keeps minute rows. Those lines colour the drawing only (`meta["level"]`); the card's
`status` stays what the service said.

Images such as posters are never linked with a token in the browser: an adapter
hands out `proxy:/path`, and `GET /api/v1/widgets/{id}/image?path=` fetches it
from the service with the adapter's `image_headers`, cached for an hour. An adapter
may override `image_source(config, path, ctx)` to turn a path into another request,
for example a camera snapshot with a session token that must not be cached
(`cache_seconds=0`). Live video goes the same way: `stream_source(config, options,
ctx)` names an HTTP-FLV stream, and `GET /api/v1/widgets/{id}/stream` relays its
bytes to the browser, which plays them with Media Source Extensions. The server
relays at most twelve streams at once.

## Writing an adapter

```python
from .base import Adapter, Context, Field, WidgetData, WidgetType, base_url

class ExampleAdapter(Adapter):
    kind = "example"
    label = "Example"
    category = "monitoring"
    description = "What it shows."
    icon = "example"          # a dashboard-icons name
    fields = (
        Field("url", "URL", type="url", required=True),
        Field("api_key", "API key", type="password", secret=True, required=True),
    )
    widgets = (
        WidgetType(kind="status", label="Status", description="...", renderer="value",
                   default_size=(2, 2), refresh_seconds=30, metrics=("value",)),
    )

    async def test(self, config, ctx):
        payload = await ctx.get_json(f"{base_url(config)}/api/version", headers={"X-Api-Key": config["api_key"]})
        return f"Example {payload['version']} answers."

    async def fetch(self, widget_kind, config, options, ctx):
        payload = await ctx.get_json(f"{base_url(config)}/api/status", headers={"X-Api-Key": config["api_key"]})
        return WidgetData(primary={"label": "Load", "value": payload["load"], "unit": "%"}, metrics={"value": payload["load"]})

    def demo(self, widget_kind, options, tick):
        from . import demo as fake
        value = fake.walk("example", tick, 5, 60)
        return WidgetData(primary={"label": "Load", "value": value, "unit": "%"}, metrics={"value": value})

ADAPTER = ExampleAdapter()
```

Rules:

- Secrets are fields with `secret=True`; they are encrypted at rest and never returned by the API.
- Raise `AdapterError` (or `AuthFailed`, `Unreachable`) with an English message and a hint; the card shows both.
- `metrics` are numbers recorded for sparklines; name them stably. They also
  give the card a **View** option that draws them as one chart (a number card
  from one metric on, any other card from two), so name them for a legend, not
  for a column.
- **A dial needs to know what full is.** A number in `%` is full at 100 by
  itself. A card that knows its own ceiling, such as a line's speed, passes it
  as `as_gauge(card, options, maximum=...)`: the dial and the LED bars both use
  it. A fetch that has to pick one number out of several for these views asks
  `single_number_view(options)`.
- **A drawing is offered, not written into the adapter.** A `list` card gets
  bars by itself. For a ring, set `ring=True` on the `WidgetType` **and** have
  the fetch write `meta["ring"] = ring_of(("Blocked", 400), ("Allowed", 600))`:
  only the fetch knows what the whole is, and slices taken from `secondary`
  would add up to something that does not exist.
- `demo()` must return believable, moving data for every widget kind; a test checks that.
- Add a test with recorded answers under `backend/tests/`, using `respx`.
