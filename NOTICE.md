# Notice

HexDeck is a fork of **nexdeck** by DerKezorm, licensed under the GNU Affero
General Public License, version 3 (see [LICENSE](LICENSE)). HexDeck keeps the
same licence: every copy of it, and every service built on it, must make its
source available under the AGPL-3.0.

## Origin

- Upstream project: <https://github.com/DerKezorm/nexdeck>
- Forked at: commit `a47793865dfebfeda150100342f80461b147722a` (release 0.15.0, 2026-09-18)
- HexDeck repository: <https://github.com/HexLions/hexdeck>

## Copyright

- Copyright (C) DerKezorm — nexdeck, the original work.
- Copyright (C) 2026 Cosimo Leoni (HexLions) — the changes listed below.

The original copyright and attribution are kept in full. Nothing here
replaces them.

⚠️ **About "nexapps" in this repository's contributor list.** 103 commits in
this history are DerKezorm's own, made before he rewrote nexdeck's history on
21.09.2026, and they carry the author address he used then,
`nexapps@users.noreply.github.com`. GitHub maps that address to an unrelated
account, so it shows up here as a contributor. It is not one: that work is
DerKezorm's, he signs as `188376159+DerKezorm@users.noreply.github.com` today,
and he told us where the entry comes from himself
([nexdeck#30](https://github.com/DerKezorm/nexdeck/issues/30)). The history is
left as it is rather than rewritten, because rewriting it would change every
commit of a published repository and every tag with it; this note is the
correction.

## What HexDeck changes

Updated at every milestone.

- **M1 — Fork and rebranding.** Product name, container image
  (`ghcr.io/hexlions/hexdeck`), environment prefix (`HEXDECK_`, with the
  original `NEXDECK_` still read as a fallback) and CI target. No functional
  change. Identifiers stored in data (database file name, backup profile,
  cookie names, browser storage keys, Docker labels, board export key,
  key-derivation salts) keep their nexdeck spelling so existing
  installations, backups and board files work unchanged. The adapters under
  `backend/app/adapters/` are as upstream has them.
- **M2 — Fill the screen.** Columns (12, 24 or 36), maximum width and
  fit-to-screen row height are settings of each board. No stored layout of
  an existing board changes; new boards and the demo are created on 24
  columns. Adapter sizes stay in twelfths and are scaled at the grid.
- **Restyle.** HexDeck's own look as a theme layer: default colour tokens
  in both brightnesses, opaque panels instead of glass, a hexagonal mark,
  favicon and app icons, hexagonal status marks, avatars and spinner, a
  hexagonal tessellation behind the board, Manrope for the wordmark, and
  "HexDeck blue" as the default accent preset. Components, layout and the
  operator's own accent and stylesheet are unchanged; nexdeck's cyan stays
  as a preset.
- **Italian.** The interface, the adapters' texts and the cards' labels in
  Italian, next to English and German. Release notes stay in English.
- **Arranging.** Several cards can be selected (Shift or Ctrl and a click)
  and moved together by drag or arrow keys; "Tidy up" in edit mode puts
  every card of a page back in reading order without gaps, sizes kept.
- **M3 — Projects and roadmap.** Projects, milestones, items and linked
  repositories in HexDeck's own database, a settings page to manage them,
  and three cards (`projects.roadmap`, `projects.project`,
  `projects.items`) for any board. GitHub is read only.
- **On the cards.** Projects are created from a project or items card
  that has none, or from the card's settings; items are added, renamed,
  ticked and deleted on the items card; milestones are added and ticked
  on the roadmap card. A notepad card (`notepad.pad`) is typed into on the
  board itself.
- **M4 — GitHub.** The GitHub adapter reads issues, pull requests with
  their review state, workflow runs and milestones next to releases, from
  a list of repositories or from a HexDeck project's linked ones. Every
  answer is kept with its ETag and asked for again with If-None-Match; the
  rate limit headers are honoured, a used-up limit is a clear message with
  the reset time and the last answer is shown meanwhile. An optional
  personal access token raises the limit from sixty to five thousand.
- **M5 — TrueNAS.** No REST call where TrueNAS has the current API. First
  done here and sent upstream as DerKezorm/nexdeck#9; DerKezorm measured it
  on a real 25.10.7 and built the final design on nexdeck's main (0.16.1),
  which HexDeck takes over: a plain GET of `/api/current` tells the current
  API apart without a key, only the version is remembered for the hour, and
  behind a proxy the hint names the proxy. The README gains a TrueNAS SCALE section and the two
  warnings that must not be buried: the secret key and the Docker socket.
- **Maintenance.** An item takes a due date and an interval in days.
  Ticking a recurring item moves its date on by the interval, counted
  from the date that was due, and it comes back to do; a one-off with a
  date finishes. The roadmap lists the dated items among the milestones,
  the items card says when each is due and lets the date be set on the
  board, and what is due or late is announced once a day through the
  notification channels (`maintenance_due`).
- **Templates.** Five board templates under `backend/app/templates/`, in
  the export's own YAML with a `template` section on top, offered under
  Settings › Boards. Installing one maps its placeholder connections to
  the installation's own (or leaves them out with their cards) and goes
  through the ordinary import with the caller's rights; the wide layout is
  drawn, the narrower screens follow.
- **Themes.** The appearance setting takes a theme: a name and the
  fifteen colour tokens of the interface for dark and for light, checked
  on the way in. Four bundled palettes (Nord, Catppuccin, Gruvbox,
  Dracula) in `backend/app/services/themes.py`, settled so that text
  clears 4.5:1 in both brightnesses; the page previews, imports and
  exports a theme as JSON. A theme with its own accent is left alone by
  the accent preset; a colour of one's own still wins.
- **Polish.** Appearance and language moved into the account menu; a
  card's headline number is kept as history even without a declared
  metric; Ctrl+Z puts the last arrangement back; four preset sizes on
  every card; *Leave demo mode* (`POST /api/v1/settings/demo/leave`)
  removes the demo connections, the cards that read them and the boards
  that were nothing but those. README rewritten with HexDeck's own
  pictures.
- **From other dashboards.** `backend/app/services/imports/` reads
  Homepage's `services.yaml`, `bookmarks.yaml` and `widgets.yaml`, and
  Homarr's (up to 0.15) config JSON, into a plan: connections with what
  is still missing, cards with a tick to leave out, warnings for what
  has no equivalent. `POST /api/v1/imports/preview` shows it,
  `/apply` makes it, through the ordinary untrusted board import; pasted
  values are never read as environment references.
- **No sign-in at home.** `backend/app/services/auto_login.py`: an
  administrator names trusted networks and one account; a browser from
  those addresses without a session gets one as that account on
  `GET /auth/me`, and a sign-out on purpose holds it off until the next
  sign-in (`/auth/auto` offers the way back). `HEXDECK_TRUSTED_PROXIES`
  says whose `X-Forwarded-For` is believed; the whole Internet is refused
  as a network. Set under System › Sign-in providers.
- **Reset from the shell.** `python -m app.tools.reset_password <user>` sets
  a new password for an account and ends its sessions; in docs/operating.md.
- **Moving cards.** `POST /api/v1/widgets/move` puts cards on another page,
  of the same board or of another one the caller may edit; the selection
  goes together. Card menus are drawn through a portal, so they are not
  cut at the card's edge.
- **TrueNAS live numbers.** The system card subscribes to
  `reporting.realtime` for one event and shows CPU usage and memory in use
  of the total (shapes read from the middleware's source, 25.x and 24.10);
  over REST the load average and the memory size stand in.
- **A notepad for everyone.** A notepad card can say that everyone who may
  see the board may write in it; `POST /api/v1/widgets/{id}/notepad`
  writes its text and nothing else, so a viewer reaches nothing else
  through it. A percentage row of a stats card is a bar and nothing
  else: the sparkline that used to take its place read as a hundred per
  cent, and drawn over the bar it was a stretched line across the row.
- **YouTube: from your subscriptions.** A second card reads the channels an
  account follows, through the data API with a key, and their videos from
  the free channel feeds. YouTube serves no home feed to any API
  (`activities.list` says the home page data is not available), so this is
  as close as it goes without keeping somebody's Google cookies.
- **A status page and a notices card.** Two cards of what HexDeck already
  knows: every card with a reachability check, with its latency, its
  availability bars and its uptime in the window, down first; and the
  notices it has sent, newest first. The availability row the app tile
  has always drawn is now a component any list row may carry.
- **The ten adapters this fork wrote are out of beta.** AMP, ProxMenux
  Monitor, UrBackup, Kubernetes, Minecraft, Steam, Shelly, NetBird, OpenWrt
  and Elasticsearch were confirmed against live instances on 2026-10-06, and
  the guard that holds the list records that this confirmation is ours, not
  upstream's. Beta here has always meant one thing, "nobody has seen it
  answer", and it comes off for that reason and no other.
- **Cards that hold cards, and a map.** The tabs card and the group came
  over with the ``cards`` field type, the two libraries behind them and the
  four lines in the grid that let a held card leave it. The topology drawing
  came with upstream's newer Proxmox and UniFi, which are what ask for it.
  Both drawings were adapted on the way in: upstream's "showcase" mode,
  which invents names for a public demo, does not exist in this fork, so the
  calls into it were taken out rather than the mode faked.
- **Spanish.** Upstream's Spanish covers what upstream has; the 421 strings
  this fork added on top (150 interface keys, 222 adapter texts, 49 labels)
  were translated here, and the 234 keys for features this fork does not
  have were taken out rather than left to rot. Spanish is now on the same
  guard list as German and Italian: a text without its translation fails
  the build. ⚠️ The translation is this fork's own work and no native
  speaker has read it.
- **Five of upstream's drawings, each with something that uses it.** The
  heading card (a title, a line or both, without the glass ground the other
  cards have, so it stands between them rather than among them); the status
  page as one wide strip of bars per service, which is what reads from
  across a room; a pair of metrics named like traffic drawn mirrored on one
  axis, in above and out below, offered wherever a card records such a pair;
  and the energy flow and the heatmap, which came with upstream's newer evcc
  and Tautulli. ``tabs``, ``group`` and ``topology`` are deliberately left
  for later: those are not drawings but a feature, a card that holds other
  cards, and they need the ``cards`` field type with them.
- **Twenty-three adapters taken over from upstream, with their tests.**
  nexdeck had reached 0.30.0 and 241 commits this fork did not have, so the
  adapters it owns were brought over as they are: Arcane, Dockhand,
  FileBrowser Quantum, FreshRSS, IMAP, Linkding, Mailpit, NeutArr, nexbeat,
  nexcrate, nexlore, nexsift, nextrmnl, OctoPrint, openmediavault, Pangolin,
  PatchMon, Qui, ReadMeABook, Real-Debrid, rTorrent, SNMP and Tracearr, with
  their 432 tests, their fixtures, their documentation rows and their German
  and Italian texts, plus the ``nexcrate`` pairing route, ``pysnmp`` and the
  ``bars`` flag on ``WidgetType`` that several of them declare.

  ⚠️ The ``bars`` flag is an upstream fix worth naming: the "Rows / Bars"
  switch used to be offered on every list card, and upstream counted that 14
  of 157 could draw it, so on the other 143 the switch changed nothing.

  ⚠️ Twelve of the twenty-three are out of beta because **upstream**
  confirmed them against a live instance. This fork has not seen them, and
  the guard that holds the list says so where somebody will read it.

  ⚠️ Seven adapters this fork wrote first exist upstream as well, written
  independently: NetBird, Kubernetes, Minecraft, UrBackup, the public
  address, Elasticsearch and OpenWrt. This fork keeps its own, which are
  the ones its tests cover.
- **Four more adapters and eight updates taken over from nexdeck 0.36.0.**
  Actual Budget (through actual-http-api), M3U Editor, nginx ignition and
  Reclaimerr came over as upstream has them, with their tests; Mailpit,
  nexlore (today's daily note), nexpulse, nexsift, ReadMeABook, Real-Debrid
  (the data used and the hoster limits), rTorrent and Speedtest Tracker were
  replaced by upstream's newer files, since this fork had not changed them.
  Their German, Italian and Spanish texts are upstream's. Twenty more
  adapters this fork had copied and never changed (AdGuard Home, Blocky,
  Docker, Frigate, Gatus, Jellyfin, Jellystat, Nexview, PeaNUT, Pi-hole,
  Plex, Portainer, Tdarr, Technitium and others) had stayed at that first
  copy and are upstream's current files now, found by comparing each file
  with every version upstream ever had.

  ⚠️ Eight of them are out of beta because **upstream** confirmed them
  against a live instance; the guard says so next to the list.

  ⚠️ GitLab, Alertmanager and Cloudflare arrived upstream in 0.34.0 the same
  week this fork wrote its own, independently and with different cards. This
  fork keeps its own, which were checked against GitLab.com, a running
  Alertmanager and Cloudflare's API, and which its tests cover.
- **Sign-in from nexdeck 0.35 and 0.36: authentik in one step, linking,
  hardening.** The authentik button and blueprint, linking one's own account to
  a provider, changing a provider in place, links dropped on a new issuer, new
  providers without automatic accounts, and the attempt cookie with its own key
  and a single-use state, with upstream's tests. Fitted here: the objects made
  in authentik are named HexDeck, and nexdeck's "session at home" is this
  fork's automatic sign-in on trusted networks, which may not link an account.
  The availability over 7 and 30 days, the card buttons in the head, the tile
  floor of a group, the network map on a phone, the in-and-out chips, the bars
  that stay while a board loads and the weather chips by the card's width are
  upstream's fixes too, merged by hand where this fork had changed the code.
- **Six adapters from nexdeck 0.37 to 0.40.** FortiGate, Papra, nexcanvas,
  nexbrand, nexpaper and nexdiary came over as upstream has them, with their
  tests and translation patterns, and the JSON API card is upstream's newer
  file with its badges. nexcanvas draws its pictures as SVG, so the image
  route took upstream's opt-in: an adapter that declares SVG gets the answer
  checked for script and served in a sandbox; every other SVG is still
  refused. Upstream's switch of its own sign-in to a shared module (nexoidc)
  was not taken; the features of 0.36 already are.
- **The iPad blur, the board as YAML, and the rest of nexdeck 0.37 to 0.40.**
  Solid bars in the installed app on iPadOS 26 (from nexdeck 0.29.2, missed by
  earlier takeovers) with the bar kept through loading, deleting a board and
  dialogs; editing a board as YAML in place; deleting every notice; the
  problems card naming findings; mail with Date and Message-ID. Merged by hand
  into this fork's code, with upstream's tests and end-to-end specs.
- **One bar, number drawings and the app catalog, from nexdeck 0.41.** The
  single bar over a board, the dial, LED bars, seven segments and chart for
  every number card, and the catalog of apps under System, Apps, whose tiles
  follow one entry on every board. From 0.41.3 and 0.41.4: a dial card drawn
  as its plain number, a dropped board that stays where it was dropped, and
  nexpaper's last day to cancel.
- **The command palette finds the links on a board, from nexdeck 0.42.0.**
- **nexdeck 0.43 to 0.48.** Pulse came over as upstream has it. TrueNAS
  interfaces, services, VMs and containers, and the notices for a hot disk,
  a failed task and a waiting update, were merged by hand into this fork's
  own TrueNAS adapter. The versions of the connected services against their
  project's newest release, a name and a logo of the installation's own, the
  pages of a board in a new order, Uptime Kuma by status page, and the Key
  figures, Countdown and Timer cards are upstream's, with upstream's tests,
  fitted to this fork's names.
- **nexdeck 0.49.0.** Arcane and Dockhand feed the updates card, a page the
  browser translated no longer goes blank, and "What's new" loads only when
  it is due.
- **Needs attention and maintenance, from nexdeck (fe59bfd).** The Problems
  card that says what needs a look, and maintenance for a connection or an
  app tile, with the database table and its migration. Ported by hand:
  upstream's muted connections, card colours, showcase mode, wall template
  and French were not taken, and this fork's Italian keeps its own words.
- **The chronicle and the daily report card, from nexdeck (10ce612).** What
  changed, newest first, with its filters and how long it is kept.
  Upstream's daily report as a message was not taken: this fork has a daily
  summary per notification channel.
- **History over months and forecasts, from nexdeck (9b98206).** Hours kept
  for 90 days and days for two years, the longer ranges on the chart cards,
  and the forecast of when a volume is full or a number reaches its red
  line.
- **What runs on what, and why it broke, from nexdeck (9dbff70, e4ad643 and
  the commits after them).** The inventory read from Docker, Portainer, a
  Synology and Proxmox, the one message for an outage that takes others with
  it, and the page of a service with what happened, what it hangs on and a
  runbook. Ported by hand. Upstream's chat, "Ask nexdeck", and what only
  serves it (its readers of container logs, the facts about what a button
  would hit) were not taken, by this fork's own decision.
- **nexdeck 1.1.1 to 1.3.0.** Ten integrations as upstream has them, with
  their tests and translation patterns: Anchor, dashdot, Stash, Syncthing
  Relay, ArchiveTeam Warrior, Wazuh, xTeVe, Your Spotify, Zerobyte and
  Maltrail. Maintenance that comes back every week, with its table and
  migration. A redirect to another host takes no credentials along; backups
  that ended in a warning turn their card yellow; fixes for Speedtest
  Tracker, FortiGate and the version of an updated service. Upstream's fix
  for a stopped Pterodactyl server was not taken, since this fork's own
  adapter already shows it grey.
- **nexdeck 1.4.0 and 1.5.0.** UniFi reads back the gateway's own speed
  tests on two cards, JSON API cards can wrap a long text, and nextasks came
  over as upstream has it, with its tests. Upstream's `card_reads.json` and
  its tool belong to custom cards, which this fork does not have.

  ⚠️ What comes from nexdeck after this is named release by release in
  [CHANGELOG.md](CHANGELOG.md), where every such entry ends in "From nexdeck"
  and the version, and in the pull request that took it, which lists each
  upstream commit as taken, already there or skipped, with the reason.
- **NetBird, cloud and self-hosted alike.** The management API with a
  personal access token, which goes in as ``Authorization: Token nbp_...``
  and not as Bearer: sent as Bearer it is refused and nothing says which
  word was wrong. Three cards: the mesh with the logins that have run out
  and the machines waiting for approval, the machines themselves with what
  needs attention first, and the setup keys, where one that still works but
  not for much longer is worth a colour because what stops working is the
  machine enrolled with it, days later. A peer that is merely asleep is not
  a fault, and one that was never seen carries the zero time, which would
  otherwise read as the year one.
- **GitLab, on GitLab.com or a GitLab of one's own.** REST API v4, read-only,
  with a token that goes in as ``PRIVATE-TOKEN`` and none at all for a public
  project. A project is named by its path, which goes into the address
  URL-encoded: sent with its slashes, GitLab answers 404, which reads exactly
  like a project that does not exist. Three cards: the project with the last
  pipeline on its default branch and what is open, the pipelines with how
  each ended, and the merge requests with what still stands between each and
  its target. The count of merge requests comes from the ``x-total`` header,
  because a page holds a hundred at most. Read from GitLab's own API
  documentation and checked against a public project on GitLab.com.
- **Alertmanager, without its configuration.** API v2, read-only, with basic
  authentication only where its web configuration or a proxy asks for it.
  ``/api/v2/status`` carries the whole configuration, webhook tokens and SMTP
  password included; only the version and the cluster are read from it, and
  a test holds that nothing else reaches a card. Three cards: the summary,
  the firing alerts with the critical ones first and an alert without a
  severity ranked as a warning, and the silences with their matchers written
  as Alertmanager writes them. Read from its OpenAPI spec at v0.34.1 and
  checked against that release running locally.
- **Cloudflare: tunnels, zones and a day of traffic.** API v4 with a custom
  API token as Bearer, and the GraphQL Analytics API for the requests and the
  security events of the last 24 hours, whose adaptive datasets are sampled
  and keep 31 days on every plan. The tunnels belong to an account, which is
  taken from the first zone when none is typed. A token Cloudflare cannot read
  comes back as HTTP 400 with its own error codes, and GraphQL refuses with
  200 and a list of errors; both are read as what they are. Read from
  Cloudflare's OpenAPI schema and its analytics documentation; the refusals
  were measured against api.cloudflare.com.
- **Caddy, through its admin API and only with GET.** The sites are read from
  the configuration, subroutes followed so a Caddyfile's sites are found, and
  the upstreams from /reverse_proxy/upstreams. That answer reports active
  requests and the failures passive health checks remember, not whether an
  upstream is up, so the cards say what was reported and colour remembered
  failures without calling anything down. Checked against Caddy v2.11.7
  running locally.
- **Memos, from its own OpenAPI spec.** The latest memos with pinned ones
  first and a tag filter written as a CEL term, and the memos whose task list
  still has something unticked, asked for with the filter's own field name
  (has_incomplete_tasks), not the answer's. The instance profile answers any
  caller, so the connection test asks for a memo. Checked against Memos
  v0.31.0 running locally.
- **Mastodon, the server card without a token.** The instance and its weekly
  activity are public and asked for without the token; the account and the
  notifications need a user token with the read scopes. The activity's first
  row is the week in progress and its counts are strings, so the card calls
  it this week. A server before 4.3 has no unread count, and the card leaves
  that line out. Read from Mastodon's documentation and checked against
  mastodon.social's public answers.
- **Spoolman, the emptiest spool first.** The spools in use sorted by what
  is left, with a bar against their starting weight and the total from the
  x-total-count header. A spool whose weight Spoolman does not know has no
  bar and is never called running out. Read from its own OpenAPI document
  and checked against Spoolman v0.27.0 running locally, verified by the
  digest GitHub publishes for its release.
- **Moonraker, for Klipper printers.** The job's progress from
  display_status, which follows the slicer's M73 rather than the file
  position that runs ahead on the first layers, the layer when the slicer
  says it, a time left estimated only past the first few percent, the nozzle
  and bed temperatures, and Klippy's own trouble ranked above whatever the
  job says. A printer object that does not exist is simply absent from the
  answer. Read from Moonraker's documentation; no printer was at hand to
  check it against.
- **UptimeRobot, API v3 and the read-only key.** The monitors with the last
  day's uptime as the mean of its hourly buckets, the ones down first, and
  the incidents still open. A monitor's answer carries its HTTP password,
  headers and API key; none of that is read. The status words come from the
  filter's description, since the schema leaves them open. Read from
  UptimeRobot's OpenAPI spec for API 3.0; the refusal of a made-up key was
  measured against its API.
- **Jackett, through two doors.** The indexers come from the Torznab endpoint
  with the API key; which of them fail, and why, comes from the admin API,
  which only a session opens. The session is the login form's: the admin
  password posted to the dashboard, or, when Jackett has none, the cookie it
  hands out at the end of four redirects. It lives on a client of the
  connection's own. A wrong key is answered with 200 and Torznab error 100,
  so the body is read first. Checked against Jackett v0.24.2813 running
  locally, with an admin password set and unset.
- **slskd's transfers, from its source.** Whether it is logged in to Soulseek,
  its shares and its version come from `/api/v0/application`, checked against
  slskd 0.26.0 running locally without a Soulseek account. The transfer lists
  have no shape in Swagger: it was read from slskd's controllers at 0.26.0,
  grouped by user and directory, with each state a set of flags written as one
  string ("Completed, Errored"), split before it is read.
- **Ombi, from the counts and the latest requests.** The counts and the
  latest requests come from Ombi's own API with its key in an `ApiKey` header;
  the longer request lists are left alone because they carry each requesting
  user's account. The request count answers without a key, so the connection
  test asks the issue count. Checked against Ombi 4.53.10 running locally,
  with requests from the admin and a plain user and one denied.
- **Homebridge through its UI's login.** The Homebridge UI has no API keys,
  so the adapter logs in as a UI user and keeps the token for the
  connection, logging in again once when it is refused; two-factor users are
  told to use a separate user. A child bridge's answer carries its HomeKit
  setup code, which is never read out. Checked against Homebridge 2.4.0
  with Homebridge UI 5.29.0 running locally under hb-service, with a child
  bridge running and stopped.
- **pyLoad, by key or by password.** pyLoad's API took the user name and
  password as basic auth until spring 2026, and since takes only API keys, so
  the adapter sends whichever is configured. Checked against pyload-ng
  0.5.0b3.dev101 running locally with a key, a download running and failed
  links, and against 0.5.0b3.dev95 with basic auth.
- **Trilium Notes through ETAPI.** The counts come from the metrics
  endpoint, which only reports counts, and the notes from a search ordered
  by the last change, which a query of one's own can replace. Hidden system
  notes are left out of the list. Checked against Trilium Notes 0.106.0
  running locally, on a new document with notes of its own added.
- **LubeLogger's reminders as it ranks them.** The urgency of each reminder
  is LubeLogger's own, and the due date is never parsed because it is written
  in the server's culture: the days and the distance left are. Checked
  against LubeLogger 1.7.3 running locally, with two vehicles and four
  reminders, with its login off and on.
- **MySpeed, against the speeds it expects.** The last test is compared with
  the expected speeds set in MySpeed itself, the same ones its gauges use.
  Checked against MySpeed 1.0.9 running locally, with real tests over
  LibreSpeed, a failed one over Cloudflare, and its password off, on and at
  the read level.
- **ESPHome through the endpoints kept for Home Assistant.** The devices and
  whether each is online come from `/devices` and `/ping`, which ESPHome
  Device Builder keeps from the old built-in dashboard. Checked against
  Device Builder 1.23.0 with ESPHome 2026.9.1 running locally, with two
  configured devices, with and without a password.
- **Owncast, public first.** Whether the stream is live comes from the public
  status; the viewers and the stream details need the admin password, and the
  broadcaster's address in that answer is never shown. Checked against
  Owncast 0.3.0 running locally, live from a test pattern pushed over RTMP
  and offline afterwards.
- **Garage through its admin API.** The health, nodes, statistics and buckets
  come from the admin API v2 as its OpenAPI spec describes it; the access keys
  listed with each bucket are never shown. Checked against Garage 2.4.1
  running locally as one node, downloaded from Garage's own site, which
  publishes no checksums.
- **Readeck, counted by its headers.** The counts are the `Total-Count`
  header of filtered lists of one bookmark, and the lists follow the filters
  of Readeck's OpenAPI spec. Checked against Readeck 0.23.4 running locally,
  with four bookmarks, two of them failing to load.
- **Node-RED's missing types, found by comparison.** Node-RED waits without
  starting the flows while a node type is not installed, yet reports the
  flows as started; the adapter compares the types the flows use with the
  installed ones. The flows are only counted, never shown. Checked against
  Node-RED 5.0.8 running locally, as an admin and as a read-only user.
- **Wiki.js, where a wrong key is a guest.** Wiki.js reads a request with a
  wrong key as a guest's instead of refusing it, so the connection test asks
  the system info, which only an administrator gets and which answers
  "Forbidden" otherwise. Checked against Wiki.js 2.5.315 running locally,
  with SQLite and four pages; its tarball is built for musl, so the SQLite
  module was replaced with the official glibc build of the same version.
- **OpenDTU, read from its source.** The totals, each inverter and OpenDTU's
  own hints come from `/api/livedata/status`, once without a serial and once
  per inverter with it, in the shape `WebApi_ws_live.cpp` writes in release
  v26.9.28. An inverter that does not answer is shown as asleep, since micro
  inverters switch off with the light. Not yet run against a device.
- **Tasmota with one command.** `Status 0` hands out the name, firmware,
  relays, power and every sensor in one answer, read in the shape
  `CmndStatus` and `MqttShowState` write in release v15.6.0. The password
  goes as HTTP Basic, which Tasmota tries before the address parameters, so
  it never lands in a log of addresses. Not yet run against a device.
- **aria2, where the secret is a parameter.** aria2's JSON-RPC takes its
  secret as the first parameter of every call and refuses a wrong one with
  HTTP 400, not 401. Checked against aria2 1.37.0 running locally, with a
  secret, downloads running, paused, waiting, finished and failed, pause and
  resume, and a wrong secret.
- **Jenkins with an API token and no crumb.** Jobs, queue and agents come
  from `/api/json` with the fields named in `tree`; the build button posts
  with the API token, which Jenkins exempts from its CSRF crumb. Checked
  against Jenkins 2.580.1 running locally, with passing, failing, running,
  queued and disabled jobs, an offline agent, and a wrong token.
- **Pi-PaaS from one summary call.** The apps, their state, address, CPU
  and memory, and the machine's temperature, memory and disk come from
  `/api/summary` with a bearer API token; the restart button posts to
  `/api/apps/<id>/restart` for an app that call listed. Checked against
  Pi-PaaS 1.2.0 (not yet released) running locally, with a running app,
  one parked after crashing, a stopped site, viewer and operator tokens
  and a wrong token.
- **openHAB, Items without a token and Things with one.** The Items come
  from `/rest/items`, which openHAB lets an anonymous user read by default;
  the Things from `/rest/things?summary=true`, which needs an
  administrator's API token. Checked against openHAB 5.2.3 running locally,
  with Items of eight types, Things of the Network binding, a command to a
  switch, and a wrong token.
- **Fronius over the local Solar API.** The site and each inverter come
  from `GetPowerFlowRealtimeData.fcgi` and `GetInverterInfo.cgi`, in the
  shapes a Symo, a Primo and a Gen24 with a battery answer as pyfronius and
  Home Assistant record them; the fixture here is written anew in that
  shape. Not yet run against an inverter.
- **Pterodactyl through the client API.** The servers and each one's live
  state come from `/api/client` and `/api/client/servers/<id>/resources`,
  in the shape the client transformers write in release v1.15.1. A node
  that does not answer marks its server instead of failing the card. Not
  yet run against a panel.
- **mailcow, and the two ways it refuses.** Containers, storage, the
  Postfix queue and the mailboxes come from `/api/v1/get/...` with an
  `X-API-Key`, in the shape `json_api.php` builds and `openapi.yaml` shows
  in release 2026-09a. A key from an address it does not allow and a wrong
  key are told apart, since the second one feeds mailcow's fail2ban. Not
  yet run against an installation.
- **BookStack through its token.** The counts and the pages changed last
  come from `/api/shelves`, `/api/books`, `/api/chapters` and `/api/pages`,
  in the listing shape and with the token format of release v26.09.1. Not
  yet run against an installation.
- **rclone's remote control, without its job list.** The speed, the files
  being copied and the errors come from `core/stats`. Since 1.75 every
  remote control call becomes a job, the card's own included, so the job
  list is not read. Checked against rclone v1.75.2 running locally as `rcd`,
  with a throttled copy, a missing file, a read-only target and a wrong
  password.
- **PeerTube from what every instance shows.** The server stats, the
  version and the newest local videos need no account. Checked against
  Framatube, PeerTube 8.3.1, on 2026-10-15.
- **Lemmy from what every instance shows.** The site's counts and the hot
  local posts need no account, through the API v3 of Lemmy 0.19. Checked
  against lemmy.ml, Lemmy 0.19.20, on 2026-10-15.
- **Cronicle, where every answer is 200.** Success and failure are the
  `code` in the body, a wrong key included. Checked against Cronicle
  0.9.136 running locally, with events succeeding, failing, running and
  disabled, the run button, and a wrong key.
- **GoatCounter within its hourly allowance.** Visitors, pages and
  referrers come from `/api/v0/stats/...`, kept ten minutes, since a token
  gets 500 API requests an hour. Checked against GoatCounter v2.7.0 running
  locally, with pageviews sent through its count API, and a wrong token.
- **Keycloak through a read-only service account.** Users, sessions per
  client and failed sign-ins come from the admin API with a client
  credentials token, the service account holding only view roles. Checked
  against Keycloak 26.8.1 running locally, with sessions, wrong passwords,
  an unknown user, a wrong secret and a realm it may not read.
- **Matrix Synapse through its admin API.** Users, rooms, reports and the
  federation list come from `/_synapse/admin` with an admin's token.
  Checked against Synapse 1.163.0 running locally, with users, rooms, a
  reported message, a user's token and a wrong one; the federation list was
  empty there and is read in the shape Synapse documents.
- **InfluxDB 2 with a read-only token.** Health, tasks and buckets come
  from the v2 API. Checked against InfluxDB v2.9.1 running locally, with a
  task failing on a missing bucket, an inactive one, a wrong token and an
  unknown organisation.
- **Kodi from its own schema.** What plays, the buttons and the library
  counts use the methods and types of Kodi's JSON-RPC schema, API version
  14.1.0. Not yet run against a Kodi.
- **KitchenOwl from its controllers.** The shopping list and the meal plan
  are read in the shapes the controllers of release v0.7.10 build, every
  moment in milliseconds as its JSON provider writes them. Its backend wants
  Python 3.14 and a library that did not build here, so it was not run.
- **llama.cpp's server from the endpoints it documents.** `/health`, `/props`,
  `/slots` and the Prometheus text of `/metrics`, the last two only when
  `/props` says they are switched on. Checked against llama-server b11734
  running locally with a 19 MB test model, two slots, an API key, a wrong
  key, a model still loading and both endpoints switched off.
- **Stalwart through JMAP.** Version 0.16 dropped the REST management API;
  the queue, the accounts and the domains are read as `x:QueuedMessage`,
  `x:Account` and `x:Domain` objects of its `urn:stalwart:jmap` capability,
  for the account the session names. Checked against Stalwart v0.16.27
  running locally, set up through its bootstrap, with messages to addresses
  that cannot be reached, a key with every permission, one with the queue
  only, and a wrong key.
- **Umami from its source.** The site list, the visitors of the last five
  minutes and the statistics of the last day, in the shapes the routes and
  queries of release v3.4.0 build, with an API key or a sign-in. Its build
  needed more memory than the machine it was written on had, so it was not
  run.
- **SFTPGo and its defender.** The status, the open connections, the users
  with their quotas and the defender's list, with an admin API key. Checked
  against SFTPGo v2.7.6 running locally with an SFTP session, an upload,
  failed sign-ins, a key of an admin allowed less, and a wrong key, which
  turned out to get the caller's address banned.
- **Container registries through the distribution API alone.** The
  catalog, the tag lists with their `Link` pages, and both ways of signing
  in: Basic as the challenge asks, or a token from the realm the Bearer
  challenge names, for that one scope. Checked against zot v2.1.22 running
  locally behind htpasswd with images pushed to it, and against ghcr.io and
  Docker Hub anonymously.
- **Traccar's devices and their last positions.** Read with a token or a
  password, the state taken as Traccar means it rather than as it reads.
  Checked against Traccar 6.16.0 running locally with positions sent as the
  OsmAnd app sends them, a device that never reported, the status timeout
  passing, a garbled token and a wrong password.
- **The NUT network protocol, spoken by hand.** `VER` and `LIST VAR` over a
  plain TCP connection to `upsd`, no library and no account, with `upsd`'s
  one-line errors turned into words. Checked against upsd 2.8.1 from Debian
  13 running locally with the dummy-ups driver on line, on battery with the
  battery low, without its driver, and asked for a UPS it does not know.
- **Woodpecker CI through its API, with Forgejo behind it.** The
  repositories with their last pipeline, the pipeline feed, the queue and the
  agents, the agent secrets left unread. Checked against Woodpecker 3.19.0
  running locally with Forgejo 17.0.0 as its forge, signed in through
  Forgejo's OAuth, one agent on the local backend, a pipeline that passed and
  one that failed.
- **Planka's boards for their due cards.** The projects with their boards,
  then each board's lists and cards, the archive and trash lists left out.
  Checked against Planka 2.2.1, the prebuilt release, running locally on
  PostgreSQL 17 with an API key, a sign-in, the terms not yet accepted, a
  wrong key and a wrong password.
- **Joplin Server through its sync API, not the notes.** A session from
  the account's own sign-in, the newest change and the item count from the
  root's children, and for an administrator the accounts with their
  storage. Written from Joplin Server's source, server-v3.7.3; not yet run
  against a Joplin Server, which ships only as a container image.
- **NocoDB's bases, tables and row counts.** Its v2 API with an account
  token, one count per table. Written from NocoDB's OpenAPI file and token
  strategy, release 2026.10.0; not yet run against a NocoDB.
- **Outline's documents, collections and people.** Its POST API with a key,
  the totals read from `pagination.total` with one row each, and the
  newest changes with their collection and author. Written from Outline's
  source, v1.12.0; not yet run against an Outline.
- **Seafile's space and libraries.** Its api2 with a token, made by
  signing in once when none is given, the account's quota and its own
  libraries. Written from Seahub's source, v14.0.9-server; not yet run
  against a Seafile.
- **MinIO through its Prometheus metrics.** The cluster and bucket pages
  with the metrics token, parsed with their labels, each figure taken once
  across nodes. Written from MinIO's source, RELEASE.2025-10-15T17-29-55Z;
  not yet run against a MinIO, whose binaries are no longer served.
- **INGV's earthquakes, after the HACS integration of caiosweet (MIT).**
  The same FDSN event service, asked for GeoJSON instead of QuakeML; no
  code taken. Checked against the live service on 03.11.2026.
- **The Civil Protection's criticality bulletin, after the HACS integration
  of caiosweet (MIT).** The same page and GeoJSON files; the municipality
  is matched by name instead of by point and polygon. No code taken.
  Checked against the bulletin of 03.11.2026.
- **A solar forecast from Open-Meteo, after the HACS integration of rany2
  (Apache 2.0) and its library (MIT).** The same API and the same temperature
  model, with hours added up instead of quarter hours; no code taken.
  Checked against the live API on 03.11.2026.
- **Bambu Lab printers over MQTT, after the HACS integration of greghesp
  (MIT).** The same local broker, topics and report; a few MQTT packets
  written here instead of a client library, no code taken. Tested against a
  small broker in the tests; not yet run against a printer.
- **TP-Link Omada's Open API, after the HACS integration of bullitt186
  (MIT).** The same token flow, sites, devices and client counts; no code
  taken. Not yet run against a controller.
- **Dahua's CGI API, after the HACS integration of rroller (MIT).** The same
  calls for the device, its disks and motion, and what that project recorded
  about real devices; no code taken. Not yet run against a device.
- **Medusa through its own API v2.** The counts come from `/stats` and the
  episodes from `/schedule`, which answers only the missed ones unless every
  category is named. Checked against Medusa v1.0.27 running locally, with
  three series added from TVmaze, a wrong key and no key.
- **HDHomeRun, from SiliconDust's guide.** `discover.json` and
  `lineup.json` as the HTTP development guide describes them; the tuner
  status page is not in it, and its fields were taken from what Homepage's
  widget reads. The device credential `discover.json` hands out is never
  read. Not yet run against a tuner.
- **Flood, whichever client it drives.** The torrents from `/api/torrents`
  with the cookie its sign-in sets, signed in once more when a read is
  refused; pause and resume send the hashes of a fresh read. Checked
  against Flood 4.16.4 running locally in front of Transmission 4.1.0,
  with a seeding and a stalled torrent, a stop and a start, a wrong password
  and a request without the cookie.
- **apcupsd's network server, spoken by hand.** The two-byte framing,
  the `status` command and the fields as apcupsd 3.14.14's own source writes
  them (`apcnis.c`, `apclibnis.c`, `apcstatus.c`). The host name and serial
  number it also sends are never shown. Not yet run against a UPS.
- **Checkmk's REST API, from its source.** The version, host and service
  endpoints and the Bearer sign-in as Checkmk 2.5.0p20 writes them, compared
  with 2.4.0, which added the POST listings. Not yet run against a site.
- **QNAP's QTS pages, after qnapstats (MIT).** The sign-in, the system,
  volume and disk pages that qnapstats 0.6.2 reads, which QTS's own interface
  uses; no code taken, the XML is parsed anew and refused when it declares a
  document type. Not yet run against a NAS.
- **RackTemp, a sister project.** The sensors from its open `/metrics`
  page, never from the per-sensor page that wants a key in the address.
  Checked against RackTemp 1.0.7 running locally with three sensors: one
  over its limit, one without limits and one that never reported.
- **NATS from its monitoring port alone.** `/healthz`, `/varz`, `/connz`
  and `/jsz`, read-only, never the client protocol. The counters run from
  the server's start and are shown as such; a server without JetStream says
  so with a 200, which the card reads as a fact, not a failure. Checked
  against nats-server v2.15.3 running locally with two accounts, two named
  clients, two streams and a durable consumer, and a second server without
  JetStream.
- **HAProxy's statistics page as CSV.** The same table the page shows,
  with `;csv` after its address, parsed by its own first line of column
  names, so a column HAProxy adds later shifts nothing. Only the first word
  of a status counts (`UP 1/3`, `MAINT(via)`). Checked against HAProxy 3.0.11
  from Debian 13 running locally, with a server put in maintenance over the
  admin socket, an unreachable server and backup, and a wrong password.
- **NGINX's stub_status, read as the text it is.** Four lines matched by
  their words, so another page of nginx, which answers 200 too, is told
  apart. Requests per second come from two readings kept in the card's
  cache, never closer than ten seconds, so two cards on one kept answer do
  not read as zero. Checked against nginx 1.26.3 from Debian 13 running
  locally, with requests held open, a reload and a refusing `allow`.
- **Consul without its internal UI endpoints.** The catalog and
  `/v1/health/state/any`, every check in one call, instead of the
  `/v1/internal/ui/` routes its own interface uses, which carry no
  promise. A token that may read nothing is answered with empty lists and a
  header saying so; the cards read the header rather than show an empty,
  healthy datacenter. Checked against Consul 2.1.0 in dev mode running
  locally, with ACLs on, a failing, a warning and a passing check, and three
  kinds of token.
- **Vault and OpenBao, state from the open endpoints.** The overview needs
  no token: `/v1/sys/health` is asked for 200 in every state and its body
  read, with `/v1/sys/seal-status` and, while unsealed, `/v1/sys/leader`
  (which answers 500 when sealed). The secret engines card reads
  `/v1/sys/mounts` with a token. Written from OpenBao v2.7.3's source and
  Vault's `/sys/health` documentation. Not yet run against an instance.
- **LibreNMS's device and alert lists, without a call per device.** Two
  lists carry everything: `/api/v0/devices` and `/api/v0/alerts`, with the
  token in `X-Auth-Token`. The API does not say since when a device is down,
  so the card shows the last poll that found it up (`last_polled`, which a
  failed poll does not write). Written from LibreNMS's source at 26.11.0
  (routes, `api_functions.inc.php`, the device resource and the fault model).
  Not yet run against an instance.
- **Snipe-IT, from its source and without a running instance.** The state of
  the assets comes from `/statuslabels` and from `/hardware` read with
  `limit=1`, because deployed and ready to deploy are not labels. The audit
  lists use `/hardware/audit/overdue` and `/due`, and the low-stock card the
  list behind Snipe-IT's own alert bell. Written from v8.8.6, including its
  errors that arrive as HTTP 200 and the 403s that are not about the token.
  Not yet run against an installation.
- **Kanboard's JSON-RPC API, read-only.** Written from Kanboard v1.2.58's
  source (`jsonrpc.php`, `app/Api/`, the JSON-RPC library under `libs/`) and
  its API documentation. Not yet run against an installation.
- **Plausible Analytics, from its source.** Visitors now, today's numbers and
  the top pages come from `POST /api/v2/query` and
  `GET /api/v1/stats/realtime/visitors` with a Stats API key as Bearer.
  Written from Plausible v3.2.2 (router, `authorize_public_api.ex`, the
  query controller) and its docs repository. Not yet run against an
  instance.
- **Matomo's Reporting API, read-only.** The overview is one
  `API.getBulkRequest` POST (`VisitsSummary.get` for the day and the month,
  `Live.getCounters` for the last 30 minutes), the top pages one
  `Actions.getPageUrls` with `flat=1`. The token is sent in the POST body.
  Written from Matomo's source at 6.0.1. Not yet run against an instance.
- **Icinga 2's REST API, read-only.** The counts come from `/v1/status/CIB`,
  the problems from `/v1/objects/hosts` and `/v1/objects/services` with a
  filter on `problem`. Written from Icinga 2's source at v2.16.7
  (`lib/remote/`, `lib/icinga/cib.cpp`) and its API documentation. Not yet
  run against an installation.
- **PiKVM, read-only.** Host power, disk activity, video signal, virtual
  drive and the PiKVM's own temperature and version, from `/api/info`,
  `/api/atx`, `/api/streamer` and `/api/msd`. Written from kvmd's source at
  v4.250 and ustreamer's state output; not yet run against a PiKVM. The
  two-step login code is worked out from the TOTP secret with the library's
  defaults.
- **Ghost's Admin API, read-only.** Written from Ghost's source at v6.85.2 (`ghost/core/server/auth/api-key/admin.ts`, the admin routes and the posts, members and newsletters endpoints) and the Admin API documentation. Not yet run against an installation.
- **The key is signed into a token by HexDeck**: HS256, the secret decoded from hex, `aud` `/admin/`, valid for four minutes and renewed every minute. A clock that differs by minutes makes Ghost refuse a right key.
- **Counts come from `meta.pagination.total`** with `limit=1` and `fields=id`; no post or member is downloaded to be counted.
- **What a user sees.** The whole instance with the application token or an
  administrator; with any other user, its projects and the overdue tasks
  assigned to it.
- **The relationship with upstream, as upstream wants it.** DerKezorm said on
  [nexdeck#30](https://github.com/DerKezorm/nexdeck/issues/30) that nexdeck
  stays a solo project and takes no pull requests for adapters or engine work,
  and that this fork is welcome to keep taking what is useful under the AGPL.
  So it goes one way: this fork takes from nexdeck and names what it took, and
  sends nothing back. The TrueNAS work of 0.16.1 was contributed before that
  and remains the one exception there will be.
- **Following upstream without merging it.** ``.github/workflows/upstream.yml``
  runs weekly, counts what nexdeck has that this fork does not, and keeps one
  issue up to date with it. The report is split in two: the adapters upstream
  owns, which come over as they are, and the files this fork has its own
  version of, where a blind merge would undo work. Nothing is merged or
  cherry-picked by the machine.
- **ProxMenux Monitor, for what the Proxmox API does not carry.** HexDeck
  already speaks the Proxmox API; the monitor on the node adds its ten
  categories of health check with a reason in words, the physical disks with
  their SMART verdict and temperature, the node's sensors, and the guests as
  it already collects them. Five read-only GETs. The verdicts are passed
  through as the monitor's own words rather than recomputed, because where
  its thresholds sit is a question for its settings page. Its API tokens,
  which it mints for exactly this purpose, stop verifying when its JWT
  secret is rotated, and the refusal says so.
- **The version where somebody is already looking.** The account menu and both
  settings navigations carry the version, with a link to the releases when a
  newer one is out. The line fetches by hand rather than through react-query,
  because the same bar is drawn on the kiosk and in the preview, where a
  component that demanded a query client would take the page down.
- **Homebox: a value that can stay off the wall, and a card per place.** The
  inventory card can leave its total out and can be told which currency to
  write, since one Homebox holds one. A second card draws what the things in
  each location are worth, or under each tag, largest first with a share of
  the whole. Homebox leaves out a place whose contents add up to nothing, so
  the card counts what it was given rather than implying that is all of them.
- **Homebox, both generations of its API.** API keys exist from Homebox 0.26
  onwards, so on an older installation the key field could not work at all
  and the card only said the key was rejected. Such an installation now
  signs in with an account instead, and the token, which the answer hands
  over with the word Bearer already on it, is kept until shortly before it
  runs out. The item export moved from ``/items/export`` to
  ``/entities/export`` in the same release: both are tried and the one that
  answers is remembered, because a 404 there is a version rather than a
  wrong address. ``AuthFailed`` may now carry a hint of its own, so the
  message can name the version that has what somebody is looking for. A
  refusal also repeats what Homebox itself said, because its two sentences
  mean different things: "authorization header or query is required" means
  no header arrived and a proxy is eating it, while "valid authorization
  token is required" means the key is unknown to that installation, which
  happens when the key has expired and when ``HBOX_AUTH_API_KEY_PEPPER``
  has been changed, since every key is stored as an HMAC under it.
- **AMP (CubeCoders), controller and single server alike.** Every call is
  ``POST /API/<Module>/<Method>`` with the session in the body. The
  instances of every target are flattened into one list; one server's
  numbers come through a login the controller proxies to it, at
  ``/API/ADSModule/Servers/<id>/API/...``. An installation without a
  controller has no ADSModule and is itself the game server, and that case
  falls back to its own status rather than showing nothing. AMP reports a
  failure as a 200 with a stack trace in it, which read as data looks like
  a server with no metrics, so it is recognised and raised.
- **A logo the collections carry only as a PNG is served anyway.** Every
  logo address the interface builds ends in ``.svg``, so a PNG-only service
  drew the grey box that means "no such logo". The proxy now falls back to
  the PNG and says what it really is in the answer.
- **Kubernetes, read-only, with a view role and nothing more.** Nodes,
  pods, deployments, the version, and the node metrics when metrics-server
  is there; when it is not, the usage rows are dropped and the card says
  why instead of drawing zeroes. Quantities are parsed as the units they
  are, so ``250m`` is a quarter of a core and ``1000M`` is not a gibibyte.
  A cordoned node is not a healthy node, a pod that has Succeeded is not a
  broken one, and a deployment scaled to nothing is not degraded.
- **OpenWrt, over the bus LuCI itself talks to.** JSON-RPC against
  ``/ubus``: the board, the system numbers, one interface's status and the
  stations on each radio, all read-only. The load averages are fixed-point
  and scaled by 65536, so a quiet router would otherwise read as a load of
  six thousand, and memory is judged by what is available rather than by
  what is free, because the page cache is not really in use. Permission
  denied arrives as ``[6]`` in a perfectly valid answer, which is also what
  an expired session looks like, so a denied call logs in again once.
- **UrBackup, through the exchange its own interface uses.** Salt, md5,
  PBKDF2 over the rounds the server names, md5 again with the random value:
  the password itself never leaves the process. An expired session is
  answered with a document that merely lacks the key that was asked for,
  so every call logs in again once before it gives up. A client whose image
  backups are switched off is not a client with a missing image backup, and
  how many days count as late is a setting, because a laptop that is away
  for a week is not a fault.
- **Elasticsearch and OpenSearch, by the colour they name themselves.**
  The health call, the index catalogue and the version, all read-only. The
  cards pass green, yellow and red through instead of inventing a verdict,
  and a one node cluster is told why it is yellow forever: a single node
  cannot place a replica anywhere. An API key and basic credentials at
  once is refused before anything is sent.
- **Shelly, both generations, on the local network.** ``/shelly`` decides
  which dialect a device speaks and the answer is kept for an hour. Gen 1
  counts energy in watt-minutes and Gen 2 in watt-hours, so the same
  device reads the same on either; a card that got that wrong would be
  sixty times out. One button that does the opposite of what the relay is
  doing, a read-only setting for a wall tablet, and clamps with nothing to
  switch get no button at all.
- **Steam, read-only and without artwork.** Three calls of the Web API:
  who the player is, what they played in the last fortnight, and how large
  the library is. A custom profile name is resolved once and kept for a
  day. No game picture is put in a row, because an address in a card is
  fetched by the browser and would tell Valve who is looking at the board.
  A private profile answers an empty list rather than an error, so the
  cards say that in words.
- **Minecraft, by the ping its own client uses.** Both editions: the Java
  server list ping over TCP, framed with VarInts written out by hand, and
  Bedrock's unconnected RakNet ping over UDP. Players, slots, version and
  the message of the day flattened out of the chat components it arrives
  in. No credential exists in either protocol, so none is asked for.
- **A host card that reads /proc itself.** Processors, memory, swap, load,
  uptime, the warmest sensor and one file system, out of the files the
  kernel writes, with no library and no agent. The processor share is the
  difference between two looks, kept in the card's cache. When
  `/host/proc` is mounted the numbers are the machine's; when it is not,
  the card says on its face that it is reading the container.
- **One updates card over several sources.** WUD, Cup and Watchtower gained an
  `updates()` hook that hands the rows they already build to a card that
  merges them with the newest release of the repositories somebody follows
  and with HexDeck's own version. Each source is asked on its own and a
  failure becomes a line of warning on the card, never the whole card.
- **A to-do card, the time of day on the agenda, and the public address.**
  The to-do list is kept on the server in the card's own options, with an
  address of its own like the notepad, and may be ticked by everyone who
  may see the board when the card says so. The iCal parser keeps the time
  of day, so the calendar card shows when, sorts inside a day and can
  leave out what is over. The public address card asks one keyless
  service once an hour and says when the address has changed.
