# Changelog

All notable changes to HexDeck, which carries on the numbering of
[nexdeck](https://github.com/DerKezorm/nexdeck) it was forked from: everything
up to and including 0.16.0 is nexdeck's own history, kept here as it was.
The format follows Keep a Changelog; the project uses semantic versioning.

## 0.40.0 (2026-12-31)

Six new services, Pocket ID 3, and loopback refused however its address
is spelled.

### Added

- **Plausible**: visitors now, today's visitors, pageviews, bounce rate and
  visit duration for one site, and its top pages, for plausible.io and the
  self-hosted Community Edition. ⚠️ Beta.
- **Matomo**: the visits, visitors, actions and bounce rate of one website
  today and this month, who is on it now, and its top pages. ⚠️ Beta.
- **Icinga**: the problems nobody has handled, hosts up and down, services by
  state, and the list of what is failing, from Icinga 2's REST API. ⚠️ Beta.
- **PiKVM**: whether the host it controls is on, its video signal and
  resolution, the virtual drive and its image, and the PiKVM's own temperature
  and version. Read-only. ⚠️ Beta.
- **Ghost**: posts published, drafted and scheduled, members in total, paid
  and free, the newsletters, and the latest posts, from the Admin API key of a
  custom integration. ⚠️ Beta.
- **Silo, in beta.** What is playing on a Silo server, with every user's
  streams and their posters, how many movies, series and items its library
  holds, and its libraries with a scan of one or of all, also from a button.
  Needs an administrator's API key and Silo's own address (port 8090), not
  its Jellyfin port. Only the posters Silo signs are fetched with the key;
  any other picture path is refused. Built from Silo's API before its 1.0.
  From nexdeck 1.14.0.

### Changed

- **Dawarich in kilometres or miles.** Both Dawarich cards get a Unit option
  (as in Dawarich, kilometres, miles), read the unit from the account's
  settings and convert, since Dawarich's API answers in kilometres whatever
  the account is set to. When the settings cannot be read, the unit named
  last stays. The month is recorded apart for each unit, so a chart never
  joins both. From nexdeck 1.15.0.

### Fixed

- **Pocket ID 3.** Pocket ID 3 moved its user list and its audit log to new
  addresses, so both cards and the connection test failed after the upgrade.
  HexDeck asks for the new ones first and falls back to those of Pocket ID 2,
  so both versions work, and it notices when Pocket ID is upgraded while
  HexDeck keeps running. A key that lacks a permission is now told which one:
  Users needs `users:read`, Recent sign-ins `audit-logs:read`.
  From nexdeck 1.15.1.

### Security

- **Every spelling of an address counts.** HexDeck refused loopback and the
  cloud metadata address only in their usual spelling, so `127.1`,
  `2130706433`, `0x7f000001`, `0.0.0.0`, `[::ffff:127.0.0.1]`, wide digits and
  a dot at the end reached the server itself from a member's notification
  channel or reachability check, and `2852039166` (169.254.169.254) the
  metadata service from any address. They are read now the way the resolver
  reads them, on every hop of a redirect and in the TCP and ping checks.
  From nexdeck 1.15.2.
- **parse5 8.1.1**, for GHSA-wp8c-jm64-5g84 (a denial of service through
  incorrect low-surrogate pairing), with entities 9 that it needs. Only the
  frontend tests use it. From nexdeck 1.15.0.
- **glob 15.0.20 and minimatch 11.0.31**, for GHSA-ph72-6qx5-m2gq and
  GHSA-w4g8-mp59-hhc3 (glob ignore patterns that let matches through) and
  GHSA-69rp-mmxg-f33g, GHSA-p9q2-3w37-w9wr and GHSA-x3pc-7mcg-p4r2 (memory
  and CPU use of minimatch patterns). Only the build and the linter use them.
- **deepmerge and picomatch** are still accepted by the dependency audit,
  until 31.03.2027: neither has a fixed version yet, and both are reached
  only by build and test tools with HexDeck's own options.

## 0.39.1 (2026-12-19)

Pi-hole takes a new app password again, a RackTemp overview card, and wger
in kilograms or pounds.

### Added

- **RackTemp overview card**: the warmest sensor, how many report, how many
  are outside their limits, and the average humidity, red like the sensors
  card as soon as one is.

### Changed

- **wger in kilograms or pounds.** Both wger cards get a Unit option (as in
  wger, kilograms, pounds) and convert from the unit wger answers in. The
  profile is read as often as the weigh-ins, so a switch to pounds no longer
  shows pound values labelled kg for an hour, and pounds are recorded apart
  from kilograms, so a chart never joins both. From nexdeck 1.13.0.

### Fixed

- **Pi-hole after a new app password.** Pi-hole ends every session when its
  settings change, a new app password included; the cards kept the old one
  and showed "rejected credentials" until the connection was saved again.
  A read that Pi-hole refuses with 401 now logs in once more. Every Test press
  and every save also left a session behind for 30 minutes, and Pi-hole keeps
  only 16: with them taken, the right password read as wrong. Sessions are
  handed back now, and full seats, too many wrong passwords and a wrong
  password each say what they are.

### Security

- Build and test tools only: **vite 7.3.8** (GHSA-p4f5-76q4-ffq7, a
  development server reachable from the network could run code) and semver
  6.3.2 and 7.8.6 (GHSA-rfgr-cjwv-66j6).

## 0.39.0 (2026-12-09)

Four new services for the lab, fourteen security fixes in the frontend
packages, and Spanish that names HexDeck.

### Added

- **Vault and OpenBao**: whether the server is sealed or not initialised
  (red), whether this node is active or standby, its version, cluster and
  leader, and the secret engines mounted, with an optional read-only token.
  ⚠️ Beta.
- **LibreNMS**: devices up, down, disabled and ignored with the active
  alerts by severity, the devices that are down and how long ago each last
  answered, and the active alerts with rule, device and severity. ⚠️ Beta.
- **Snipe-IT**: assets by state (deployed, ready to deploy, pending, archived),
  the assets overdue or due for an audit, and the consumables, accessories,
  components, models and licenses running below their minimum. ⚠️ Beta.
- **Kanboard**: open and overdue tasks, the tasks that are late and for how
  long, and the columns of one project's board with their limits. ⚠️ Beta.

### Security

- **DOMPurify 3.5.1** for GHSA-qm7q-q8h9-jg8q and GHSA-hrxw-jjj6-2g2j, and
  **react-router 7.18.7** for GHSA-2rq8-3rm6-2w8f, GHSA-mjj8-rxh9-q8f5 and
  GHSA-qhgm-jj2j-75wj. From nexdeck.
- Build and test tools only: terser 5.51.4 (GHSA-6jpm-p5cq-9q44), cross-spawn
  7.1.2 (GHSA-ghv9-86vm-4v8m), and glob 14.0.9 and minimatch 11.0.12 through
  the overrides (GHSA-qxr8-q827-836c, GHSA-c6wh-w8c3-cv3g,
  GHSA-c859-jr93-m5j4, GHSA-cf2h-pxjq-68xw, GHSA-hqmv-qgp3-jx75).

### Fixed

- **Spanish says HexDeck.** Twenty-six Spanish texts still named nexdeck,
  among them the environment variables to set (`NEXDECK_DEMO`,
  `NEXDECK_LOG_LEVEL`, `NEXDECK_SECRET_KEY`), which do nothing in HexDeck;
  they name `HEXDECK_` now.

### Documentation

- Getting back in without a compose file, on TrueNAS, Unraid or Portainer,
  and SiteWatcher as an example for the JSON API card. From nexdeck.

## 0.38.0 (2026-11-29)

Five new services, SMB sessions on TrueNAS, and charts of several Prometheus
queries, with nexdeck 1.9.0 to 1.12.0.

### Added

- **SMB sessions on TrueNAS.** The services card counts the open SMB
  sessions, and a new SMB sessions card lists who is connected from which
  machine and since when, one row per user and machine. TrueNAS 25.10 keeps
  them private, so they are not asked there and the card says so in grey.
  From nexdeck 1.9.0 and 1.9.2.
- **Arcane 3.** The cards and buttons ask Arcane 3 the way it wants, and fall
  back to Arcane 2. From nexdeck 1.9.0.
- **nexnotes**, ⚠️ Beta: the pinned notes, and one note or checklist that is
  ticked off right on the card. While nexnotes cannot be reached the card
  keeps its last state with an amber line saying since when. From nexdeck
  1.11.0.
- **Home Assistant: several entities as one number** (sum, average, lowest,
  highest, how many, how many on) and a history chart of several entities.
  An entity card can be set to a number of decimals. From nexdeck 1.12.0.
- **Prometheus: several queries on one chart**, up to six, over the last 30
  minutes, 6 or 24 hours, read from `query_range` so the chart is full at
  once, each curve with its own label, colour and unit, and the thresholds as
  dashed lines. From nexdeck 1.12.0.
- **Bambuddy**, ⚠️ Beta: what the Bambu Lab printers in Bambuddy are doing,
  the spools in their AMS with the colour of each filament, and the print
  queue. From nexdeck 1.12.0.
- **The nexpaper deadlines card names a follow-up.** From nexdeck 1.9.0.
- **NATS**: whether the server is healthy, its clients busiest first, and
  the JetStream streams with what their consumers still have to take.
  ⚠️ Beta.
- **HAProxy**: sessions and requests, which backends answer, and every
  server with its health check, from the statistics page. ⚠️ Beta.
- **NGINX**: active connections, what they are doing, requests per second
  and dropped connections, from the stub_status page. ⚠️ Beta.
- **Consul**: whether the servers have a leader, the services with their
  health, and the checks that are failing. ⚠️ Beta.
- **Pi-PaaS**: the apps on a Raspberry Pi running Pi-PaaS, which ones
  crashed or stopped answering, the CPU temperature, and a button to
  restart an app. Needs Pi-PaaS 1.2.0, not yet released. ⚠️ Beta.

### Fixed

- **TrueNAS 24.10 over https connects.** It answers the current API's address
  with a redirect to its web interface instead of 404; that redirect now means
  "no current API", and the WebSocket no longer follows it. From nexdeck 1.9.1
  and 1.9.3.
- **The card sheet brings its question into sight.** With two connections of
  a kind, the question which one, and any refusal, stood above the list where
  whoever had scrolled down did not see them. From nexdeck 1.9.2.
- **The JSON API card keeps its decimals**: 0.07 no longer reads 0.1. From
  nexdeck 1.12.0.
- **A refused or failed answer is not kept** in the few seconds' answer cache,
  so the next read asks again. From nexdeck 1.12.0.
- **The icons and the service worker are asked for again before use**, so an
  installed web app picks up a new icon. From nexdeck 1.10.0.

### Security

- **i18next 26.7.2** for GHSA-6jcc-5g8w-32mx, where i18next's deepExtend
  recursed into inherited built-ins and could be made to stall.
- The picomatch advisory GHSA-fc5q-39xc-vjpf is accepted until the end of the
  year: it reaches only the build and test tools, and no fixed release exists.
  From nexdeck 1.9.0.

## 0.37.0 (2026-11-16)

Eight new services, Synology with two-factor sign-in, and charts that name every line.

### Added

- **Synology with two-factor sign-in.** A Synology connection whose account
  signs in with a second factor no longer fails: once it is saved, an admin
  enters the six-digit code from the authenticator app or Synology Secure
  SignIn, and DSM keeps HexDeck as a trusted device, so no code is asked again.
  The code is never stored, the device credential is kept encrypted, never shown
  and never exported, and it is dropped when the address, the user or the
  password change; the device can be removed again from the same place. Checked
  on DSM 6.2, not yet on DSM 7. Contributed to nexdeck by iamevl; from nexdeck
  1.6.0.

- **Piwigo**, ⚠️ Beta: the photos and albums of a gallery, the photos of each
  album with its sub-albums, and the users with their last visit for an
  administrator's key. Built from Piwigo's source, not run against a gallery.
  From nexdeck 1.8.0.
- **Medusa**: the series it follows, the episodes it missed and the ones
  coming up, on a calendar card like Sonarr's. ⚠️ Beta.
- **HDHomeRun**: which tuners are busy, on what channel and with what
  signal, and how many channels it receives. ⚠️ Beta.
- **Flood**: the torrents of whatever client it drives, their speed, and
  pause or resume. ⚠️ Beta.
- **UPS through apcupsd**: an APC UPS straight from apcupsd, without NUT:
  charge, runtime left, load, input and whether it runs on battery, and its
  details. ⚠️ Beta.
- **Checkmk**: how many hosts and services of a site are fine, and the
  problems, worst first. ⚠️ Beta.
- **QNAP**: processor, memory and temperature of a NAS, how full its
  volumes are, and the health of its disks. ⚠️ Beta.
- **RackTemp**: the temperature and humidity of every rack sensor, against
  the limits set for it, and which ones stopped reporting. ⚠️ Beta.

### Changed

- **nextasks is out of beta**, released by its maintainer on 2026-11-09. From
  nexdeck 1.8.0.
- **Every dialog is named by its title**, so a screen reader says what it is
  about when it opens, and each connection's Edit button names the connection.
  The first from nexdeck.

### Fixed

- **Every line in the chart popup.** On a chart card with more than one line,
  the popup of the 7 d, 30 d and 1 y ranges named only the first line. It now
  names every line at the moment under the pointer, with its colour, name and
  value, and each line gets its own dot. From nexdeck 1.5.1.
- **The chart over a day has a popup too, and its lines keep off the legend.**
  Pointing at the short chart of a chart card names the time and every line's
  value, as the longer ranges already do. In a small card the lines ran over the
  legend below them; they now fill the space they are given. From nexdeck 1.6.0.
- **BookOrbit 3.** From BookOrbit 3.0 the reading and recently added shelves
  come wrapped in an object with the size of the shelf; the connection test
  stayed green while every shelf card turned red. Both shapes are read now, and
  on BookOrbit 3 the Library card counts every book being read, past the fifty a
  shelf hands out. From nexdeck 1.7.0.
- **A port typed into its own field works for IMAP.** A number field is kept
  as 994.0, and the IMAP adapter could not read that back. From nexdeck 1.8.0.
- **A UPS that sends its power as 0** beside a load above 0 no longer shows 0 W:
  the power is worked out from the load and the rated watts, as for a UPS that
  sends no power at all. From nexdeck 1.8.0.
- **The state of a UPS** is translated: "On line", "On battery", "Battery
  low" and the other words a UPS card shows stood in English in every
  language, on the UPS through NUT too.

## 0.36.0 (2026-11-11)

Speed tests from UniFi, help when a connection is refused, a board that loads lighter, and nextasks in beta.

### Added

- **Speed tests from UniFi.** Two new UniFi cards read back the speed tests the
  gateway runs itself, on its schedule or by hand, so no second container is
  needed for it: Speed test shows download, upload, latency and how long ago, and
  Speed test history draws them over a day, a week, a month or three, as a line
  or as bars. On a gateway with more than one internet line each line is drawn
  apart, and a card can keep to one of them. Works with the API key and with a
  local account. From nexdeck 1.4.0.
- **Wrap long text on JSON API cards.** Both JSON API cards have a switch that
  breaks a long text onto further lines instead of ending it in "…": the value of
  the Value card, and the titles, subtitles and values of the List card. Off by
  default, so cards already on a board look as before. From nexdeck 1.4.0.
- **nextasks, ⚠️ Beta.** Four cards for the tasks of a family or a small group:
  Today in nextasks counts what is overdue, due today and due in the next 7 days
  (red with anything overdue, yellow from five due today); Due tasks lists them,
  overdue first, each opening in nextasks; Assigned to me counts the open tasks of
  the token's account and lists the first; Task list shows the open tasks of one
  list, such as the shopping list. A read token is enough, days are counted in the
  account's time zone, and spaces the account has hidden stay off the cards. Notes,
  attachments and tags never reach a card. From nexdeck 1.5.0.
- **An address another connection already has** is remarked on under the
  field while a connection is entered or edited, with the name of the other
  one. It is a remark and stops nothing: two connections to one service, with
  two accounts or two tokens, stay allowed.

### Changed

- **A refused connection test names the host that was asked**, after the
  advice to check the key: a second Proxmox entered with the address of the
  first one is refused with a token that is correct, because the token
  belongs to the other machine. Only the host and the port are named, never a
  user name or a password written into the address.
- **A pasted key or token** is stored without the space or the tab a copy
  picks up beside it; the field is masked, so it showed nowhere and the
  service refused the key. A password is stored as typed, and so is a secret
  of several lines.

### Fixed

- **Opening a board** no longer downloads the catalogue of every adapter. The
  settings sheet of a card asked for it while still closed: 94 kB compressed
  out of the 121 kB a board load took. It is asked for when the sheet opens.
- **The built JavaScript and CSS are kept by the browser.** Their names carry
  a hash of their content, and they went out with no word about caching, so
  without a service worker (plain http on a home network) a browser could
  fetch them again on every visit. They now say they never change.

## 0.35.0 (2026-11-06)

What runs on what, one message for an outage that takes others with it, and a page that says why a service broke.

### Added

- **What runs on what.** HexDeck asks Docker, Portainer, a Synology and Proxmox
  every hour which containers and guests they run, with their addresses and
  published ports, and works out which service runs in which. The same address
  and port is taken as given; a name that only looks alike, or a match behind a
  reverse proxy, is proposed for a yes or a no. Under System, Inventory
  everything stands as a tree and as a map with one column per machine. Nginx
  Proxy Manager says where it forwards. From nexdeck 0.49.0.
- **Why is it broken?** A red or yellow card, a row of the attention card and a
  line of the chronicle have a "Why?" that opens a page of the service, for
  administrators: since when it is in trouble, what happened in the two hours
  before to it and to what it runs on, what it hangs on and what hangs on it, its
  check and cards, its container's buttons, and a runbook of your own. From
  nexdeck 0.49.0.
- **One message for an outage that takes others with it.** When a host, a
  container or a guest goes down, what runs on it waits a moment, and then one
  message goes out with the list. Their cards say "because Synology is down"
  instead of their own reason. From nexdeck 0.49.0.

## 0.34.0 (2026-11-06)

Maintenance that can come back every week, a chronicle, history over months with forecasts, needs attention, and 21 new integrations from nexdeck and after HACS.

### Added

- **Maintenance every week.** For backups, updates and restarts that come
  back, the maintenance dialog of a card plans a window on chosen days, from a
  time, for one to 24 hours. Shortly before each start HexDeck puts the
  connection or the app tile into maintenance by itself, so nothing about it is
  told, no outage is opened and the availability bars draw the time grey, just
  as with maintenance set by hand. "End now" ends this week's window and leaves
  the plan. The time is the clock of the browser it was set in, and stays the
  same across summer time. `POST /api/v1/maintenance/plans`. From nexdeck 1.3.0.
- **History over months, and forecasts.** Hours are kept 90 days and days
  two years, with the lowest and highest of each, beside the share of each
  volume and the duration of each backup. Chart cards switch between 24
  hours, 7 days, 30 days and a year. A forecast says when a volume is full, a
  number reaches its red line or a backup gets slower; it is drawn on in the
  chart and told once, under two weeks, as "Something is full or reaches its
  red line soon". `HEXDECK_HISTORY_HOUR_DAYS`, `HEXDECK_HISTORY_DAY_DAYS`.
  From nexdeck 0.49.0.
- **Chronicle**, in the account menu: what changed, newest first, one
  heading a day. Cards that turned yellow, red or green again, services that
  stopped answering and came back, maintenance, a service that runs another
  version, containers that restarted or were created anew, and for
  administrators the changes made in HexDeck: connections and cards added,
  changed and removed, sign-ins and refused ones. Filters for the kind of
  line, 24 hours to a year, and words. Everybody else sees the lines about
  boards they may open. Kept for a year (`HEXDECK_KEEP_EVENTS_DAYS`). From
  nexdeck 0.49.0.
- **What happened** and **Daily report**, two new cards: the latest lines of
  the chronicle, and what happened in the last 24 hours and what is still
  red. As a message, the daily summary of each channel stays as it was. From
  nexdeck 0.49.0.
- A yellow or red card says **since when** next to its reason, also after a
  restart, from the chronicle.
- **A backup that is too old** turns the card yellow: Backrest, Kopia and
  Duplicati hold the last good backup of every plan, source or job against a
  limit of the connection, 26 hours unless set otherwise. A connection whose
  backups run less often than once a day should raise "Too old after
  (hours)", to about 200 for a weekly one. From nexdeck 0.49.0.
- The **Updates** card says how old the newer release is.
- **Needs attention**: the Problems card grew into a card that says what
  needs a look, from every board of the board's owner: the cards that are
  yellow or red with their reason, the services whose check fails, and the
  warnings of the bell the owner has not read yet, red before yellow and the
  newest first, each with its board and since when. A row leads to the card
  on its board, or to the service if the card is told to; what does not fit
  opens as the whole list. Waiting updates stand on a quiet line and never
  colour it. From nexdeck 0.49.0.
- **Maintenance**: an administrator puts a connection, or a single app tile,
  into maintenance for one to eight hours or until a time, from the wrench on
  the card. Until then nothing about it is told, in the bell or on any
  channel, and no outage is opened; a service that rejects its credentials is
  still told. The cards keep showing what they read and say until when. The
  availability bars draw the time grey and leave it out of the share of time
  a service was up. `POST /api/v1/maintenance`. From nexdeck 0.49.0.
- **Joplin Server**: when the notes last synced and how many items it
  holds, and for an administrator every account with its storage and quota.
  The notes themselves stay unread. ⚠️ Beta.
- **NocoDB**: the bases and their tables with how many rows each holds,
  the largest first. ⚠️ Beta.
- **Outline**: the documents changed most recently with their collection,
  author and time, and how many documents, collections and people the wiki
  has. ⚠️ Beta.
- **Seafile**: the space the account uses of its quota, and its libraries
  with their size and last change. ⚠️ Beta.
- **MinIO**: space used and free, nodes and drives online, and the buckets
  by size, from its Prometheus metrics. ⚠️ Beta.
- **Arcane and Dockhand** feed the Updates card, next to What's Up Docker,
  Cup and Watchtower: the containers whose image has an update, as each last
  checked, without the buttons of their own cards. A source that has not
  checked yet says so on a row of its own instead of "Everything is up to
  date", and so do environments that did not answer. From nexdeck 0.49.0.
- **Nine integrations from nexdeck 1.1.1**, every one ⚠️ Beta:
  - **Anchor**: notes with those pinned, with a reminder and archived, the
    notes changed last, and the reminders in the order of their time.
  - **dashdot**: CPU with the busiest core, memory, storage and network of
    the machine it runs on.
  - **Stash**: the numbers of the library and the tasks it runs, with a
    button that scans for new files and one that stops every task.
  - **Syncthing Relay**: sessions, connections, throughput and the traffic
    of a strelaysrv, read from its status address.
  - **ArchiveTeam Warrior**: its state, the project it works on and the
    items in hand, read from the stream its own page uses.
  - **Wazuh**: agents active and silent, and the manager's daemons, red
    when one has failed.
  - **xTeVe** (and Threadfin): whether it runs, its version and guide
    source, and buttons that update the playlists and the guide and map the
    channels again.
  - **Your Spotify**: tracks played today, this week and this month, and
    the ones played last.
  - **Zerobyte**: every backup schedule with its source, destination and
    next run, a button that runs one now, the repositories, and yellow when
    the last good backup is older than the connection allows (26 hours by
    default), told once as "A backup is too old".
- **Maltrail** ⚠️ Beta: today's events by severity with the last one,
  yellow with a high one, the latest findings and the events of the days
  before. It signs in the way Maltrail's own page does, with the old digest
  and with the PBKDF2 proof of the newer releases. From nexdeck 1.2.0.
- **INGV earthquakes**: the latest earthquakes in and around Italy with
  their magnitude, depth and distance from a place, and how many in the
  days chosen. ⚠️ Beta.
- **Protezione Civile**: the Italian Civil Protection's alert for a
  municipality, today and tomorrow, for floods, landslides and storms. ⚠️
  Beta.
- **Solar forecast**: what your panels should make today, tomorrow and in
  the week, from Open-Meteo, without an account. ⚠️ Beta.
- **Bambu Lab**: what a 3D printer on your network prints, how far along,
  its temperatures and errors, and the filament in its AMS. Not yet run
  against a printer. ⚠️ Beta.
- **TP-Link Omada**: the gateways, switches and access points of a
  controller, whether they are connected, and how many clients they carry.
  Not yet run against a controller. ⚠️ Beta.
- **Dahua**: a camera or recorder, also relabelled ones such as Amcrest, with
  its model and firmware, motion now and the state of its disks. Not yet run
  against a device. ⚠️ Beta.

### Fixed

- **A page the browser translated** (Chrome, Edge or an extension) no longer
  goes blank the next time something on it changes. The translator swaps
  texts for its own elements, and the page tripped over the texts it no
  longer found. From nexdeck 0.49.0.
- **A redirect to another place takes no credentials along.** httpx drops
  only `Authorization` on such a hop, so an API key sent in a header of its
  own went on to whatever host a service named. Now a hop to another host,
  another port or from https down to http keeps only harmless headers, and a
  POST redirected there is refused. From nexdeck 1.1.1.
- **Speedtest Tracker**: the history asks for its pages with `page[number]`,
  as the API reads it. From nexdeck 1.1.1.
- **FortiGate** no longer counts the template of a dial-up tunnel as a
  tunnel that is down when its clients name it as their parent. From
  nexdeck 1.1.1.
- **An updated service** shows as current within the hour. Its version was
  kept for six hours, so the card went on saying a newer release was out;
  a service behind the newest release is now asked again after half an
  hour. From nexdeck 1.1.1.
- **A backup that ended in a warning** turns its card yellow: Zerobyte,
  Backrest, and Kopia with errors. The rows said so already, but the cards
  counted only failed and too old backups; the summary cards now count these
  runs as Warning. A Kopia snapshot that is running stays yellow in its row
  and leaves the card alone. From nexdeck 1.2.0.

### Changed

- Problems cards that exist keep doing what they did: only their own board,
  no bell, no updates, and a row opens the service. Each of these is a setting
  of the card now; new cards start with every board, the bell, the updates and
  the card on its board. The database gets a table for maintenance and its
  version 17, which writes these old answers into the existing cards.
- **What's new** loads only when it is due, the first time after an update,
  instead of with every board, which keeps every release note out of the
  first load. From nexdeck 0.49.0.
- **The first start is quicker**: every integration is loaded while the
  server starts instead of by the first request that needs one. From
  nexdeck 1.1.1.

### Security

- oauthlib 4.0.1, for GHSA-3jp2-3mrg-2vxc.
- pyasn1 0.6.5, for four advisories; glob 14.0.3 and minimatch 11.0.3 for
  the build tools, through npm overrides. The dependency audit can accept an
  advisory that has no fix yet, for one package and until a day: deepmerge's
  (GHSA-gcqx-w48m-w2h4), reached only while building, until 31.12.2026.
  From nexdeck.

## 0.33.1 (2026-10-25)

Key figures, a countdown and a timer from nexdeck 0.48, and the UPS load drawn over time.

### Added

- **UPS load**, a new card for a UPS through NUT: the load in percent over
  the last hour, 6 hours or day, with the power drawn and the nominal power,
  to see how hard the UPS works across the day. The UPS card could already
  be drawn as a chart, but with charge, load, runtime and watts on one scale.
  The history is HexDeck's own, so the line starts when the card is added.
- **Key figures**, a new basic card: numbers from several connections in
  one grid, such as the processor of the NAS, the downloads and the blocked
  queries. Each tile is a number card of the page with its value, unit and
  colour, and keeps its own settings, opened from the tile while the board
  is arranged. The cards are picked in the settings, which offer only cards
  that show a number. The grid works out its rows from the number of tiles
  and the shape of the card, or keeps to one, two, three, four or six
  across. A yellow or red tile is tinted, has a coloured edge or a dot, and
  can draw its history behind the number. Made for wall displays. From
  nexdeck 0.48.0; dragging a card in and adding one from the last tile need
  groups that take cards by dragging, which HexDeck does not have yet.
- **Countdown**, a new basic card: the days until a date, such as a
  holiday, and hours and minutes in the last two days when a time is set.
  Every year for a birthday; once the day is past it counts the days since
  or says that it is here. From nexdeck 0.48.0.
- **Timer**, a new basic card: start, pause, go on, reset, a minute more,
  and quick picks that start at once, such as a kitchen timer on a wall
  tablet. It runs in the browser, each browser its own, and keeps running
  across a reload. When it is done the card flashes until somebody taps it,
  and rings for a minute unless it is set to flash only. From nexdeck
  0.48.0.

### Changed

- **"Runtime left" on the UPS (NUT) card,** not "Runtime": it is how long the
  battery lasts at the present load, and was read as how long the UPS had
  been on.
- **Yellow from and Red from colour the number in every view,** so a tile
  of key figures takes its colour from them whatever the card's view; the
  plain number and the rows do not read them, and the card's status stays
  what the service said. A card that is a tile offers the two lines in its
  settings. From nexdeck 0.48.0.

## 0.33.0 (2026-10-24)

What nexdeck did from 0.43 to 0.48: Pulse, more TrueNAS, service versions, a name and logo of your own, and pages in a new order.

### Added

- **Pulse**: an overview of what Pulse watches on Proxmox, Docker and the
  rest, the resources that need a look (Pulse 6.5 or newer), and the active
  alerts, read with a token that has monitoring:read alone. From nexdeck
  0.44.0. ⚠️ Beta.
- **TrueNAS: interfaces, services, and VMs and containers.** Three more
  cards: every network interface with its link, address and live traffic,
  the services that start with TrueNAS and whether they run, and the
  virtual machines and containers with their state. Taken from nexdeck
  0.46.0 into HexDeck's own TrueNAS adapter, which already had the disks,
  apps, tasks, scrub and update; written from TrueNAS 25.10's source, not
  yet run against a TrueNAS.
- **Notifications for a hot disk, a failed task and a waiting update.** The
  TrueNAS disks, tasks, apps and system cards can now tell when a disk gets
  hot, a snapshot or replication task fails, and an update waits. The SNMP
  uplink event that was already sent can now be subscribed to as well. From
  nexdeck 0.46.0.

- **Versions of the connected services.** System, Integrations shows the
  version each connection runs, read from what its connection test says, and
  whether a newer release of its project is out on GitHub; the Updates card
  lists the services behind, every one or only those picked, and can show
  what is up to date as well. Read every six hours. GitHub is asked only
  while Check for updates is on under System, About. From nexdeck 0.47.0.
- **A name and a logo of the installation's own.** Under System,
  Appearance: in the browser tab, the bar, the sign-in page, the installed
  app and on wall displays, with "with HexDeck" under it on the sign-in page.
  The logo is checked like an uploaded icon and goes into every backup. Both
  are public, since the sign-in page shows them. From nexdeck 0.47.0.
- **Pages of a board in a new order.** Under Board settings, Pages, every
  page has a handle, dragged or moved with the arrow keys as in the list of
  boards; the whole order goes to the server in one call,
  `PUT /boards/{slug}/pages/order`. From nexdeck 0.48.0.

### Changed

- **Uptime Kuma by status page, and out of beta.** The Monitors and Up and
  down cards can keep to one status page by its slug, matched by monitor
  number on Uptime Kuma 2 and by name on 1.23, and the summary names what is
  down. Groups and push monitors no longer read -1 ms, and the counts follow
  the name filter. nexdeck saw it against a real 1.23.17. From nexdeck 0.48.0.

### Fixed

- **Proxmox cards stayed empty when the token was short of rights.** The
  node card and the guest cards now say which right is missing, the map shows
  such a node as online instead of 0 %, and the connection test names the
  missing rights. From nexdeck 0.45.0.

- **Two pages of one name shared one address,** and the second could not be
  opened at all. Every page of a board now gets an address of its own, and
  the add-page dialog says why its button is off while the name is empty.
  From nexdeck 0.43.0.

- **The Updates card asked GitHub for HexDeck's newest version whatever
  the switch under System said.** It now goes through Check for updates,
  as its help always said; with the switch off it shows only what a check by
  hand found.

### Security

- **certifi 2026.10.19.** The older bundle still trusted emSign roots whose
  intermediate keys were compromised (GHSA-6q48-6c7w-9gw2). From nexdeck
  0.46.0.

## 0.32.2 (2026-10-24)

The edit bar no longer covers the last row.

### Fixed

- **In edit mode the bar no longer covers the last row.** The bar with Add
  widget and Done lay over the bottom of the last row's cards, resize corner
  and all, and the page ended there, so they could not be resized. The page
  now leaves room under the board while editing. On a board whose rows fit
  the screen the rows also grew as the page scrolled, so the last row
  followed the window down; they are now measured from the top of the page.

## 0.32.1 (2026-10-24)

More from TrueNAS, and security updates for twelve npm advisories.

### Added

- **More from TrueNAS.** Three new cards: Disks, with each disk's
  temperature, model and pool, the hottest first; Apps, with their state and
  which have an update; and Snapshots and replication, with how each task last
  ended and why it failed. The pools card says when each pool was last
  scrubbed, with its errors, or how far a resilver is; the system card names
  the update TrueNAS offers. The new cards need the current API, so https;
  a Read-Only Administrator's key reads them all. ⚠️ Written from TrueNAS
  25.10's source, not yet run against a TrueNAS.

### Changed

- The README names copying cards, cards left off the phone, and System ›
  Card status.

### Security

- DOMPurify 3.4.17, fast-uri 3.1.9, serialize-javascript 7.1.4, undici
  7.30.1 and Zod 4.6.7, for twelve advisories.

## 0.32.0 (2026-10-22)

A UPS on battery says so, Woodpecker CI and Planka, and guides in docs/.

### Added

- **A UPS on battery is said in words.** Two new events, "A UPS runs on
  battery" (with the runtime left, and again when the battery runs low) and
  "A UPS is back on mains power", from the UPS (NUT) card. A new channel
  starts with the first one on; an existing channel can tick both.
- **Woodpecker CI**: pipelines running and waiting, the repositories whose
  last pipeline failed, and the latest runs. ⚠️ Beta.
- **Planka**: the cards that are due across the boards, overdue ones first,
  and how many fall due this week. ⚠️ Beta.

### Changed

- **Guides in docs/.** Signing in and second factors, notifications and
  their channels, reverse proxies, and troubleshooting, linked from the
  README.
- Vitest 4.1.12, for GHSA-qxg6-89mg-rqv8 and GHSA-xp26-3454-mjgp.

### Fixed

- The upstream report workflow writes only into the issue it opened itself,
  and puts commit titles and file names in as plain text.

## 0.31.1 (2026-10-21)

More from a UPS through NUT: the power drawn and a details card.

### Added

- **More from a UPS through NUT.** The UPS card shows the power drawn in
  watts, and
  a new UPS details card shows the model, battery voltage and type, input
  frequency, output, nominal power, the low-battery limits, beeper,
  self-test and driver.

### Fixed

- **A UPS that pads its maker's name** (a CyberPower on TrueNAS said `1 `)
  is named by its model in the connection test.

## 0.31.0 (2026-10-20)

Backups that leave the machine, HexDeck for Prometheus, copying and hiding cards,
and four integrations, a UPS straight from NUT among them.

### Added

- **Copies off the machine.** `HEXDECK_BACKUP_COPY_DIR` names a folder off
  the data volume, such as a mounted NAS share; every scheduled snapshot and
  every backup made by hand also goes there as the encrypted archive the
  Download button makes. The last `HEXDECK_BACKUP_COPY_KEEP` (14) stay.
  Settings > Backups says whether the last copy worked.
- **`/api/metrics` for Prometheus.** Which cards fail, how long their reads
  take, live connections, the newest snapshot and whether its copy worked.
  Off until `HEXDECK_METRICS_TOKEN` is set, then only with that token.
- **Copy cards.** The move menu of a card in edit mode also duplicates it on
  its page or copies it onto a page of another board.
- **Hide on a phone.** A switch in a card's settings leaves it out of the
  phone's stack; the wide board and the tablet keep it.
- **SFTPGo**: who is connected now, how full each user's quota is, and the
  addresses its defender has banned. ⚠️ Beta.
- **Container registry**: the repositories of any OCI or Docker registry,
  and the tags and newest version of one image, on zot, Distribution,
  Harbor, ghcr.io or Docker Hub. ⚠️ Beta.
- **Traccar**: which GPS trackers are online, when each was last heard
  from, how fast it moves and its battery. ⚠️ Beta.
- **UPS (NUT)**: a UPS straight from its NUT server, such as TrueNAS's UPS
  service, with no PeaNUT in between: charge, runtime left, load, input
  voltage, and red when it runs on battery. ⚠️ Beta.

### Security

- **Vite 7.3.7.** The development server's launch-editor could be made to
  run commands or test for files on Windows (GHSA-r825-w8mm-5pxw,
  GHSA-698v-4r3x-3vcv, GHSA-587h-7wmj-h5pm). Only the development server
  used it; the built app does not contain it.

## 0.30.0 (2026-10-19)

A page that says how every card is read, a snapshot before each update of the
database, the secret key from a file, and three integrations.

### Added

- **System > Card status.** For administrators: every card that is being
  read, when it was last read, how long it took, when it is read next, how
  many failures in a row have slowed it down, and for an unexpected failure
  the reason the card itself keeps to the server log.
- **A snapshot before the database is migrated.** A start with migrations
  to run first writes an automatic snapshot of the database as it was,
  named `…-before-schema-N`. An update by Watchtower or a re-pull took no
  backup before.
- **`HEXDECK_SECRET_KEY_FILE`** and `HEXDECK_SECRET_KEY_PREVIOUS_FILE` read
  the keys from files such as Docker secrets, so the key need not sit in
  the compose file.
- **The command palette finds the links on the board.** Bookmarks, link
  buttons and the saved links of Karakeep, Linkwarden and Linkding cards
  appear as a Link group in Ctrl+K. From nexdeck 0.42.0.
- **llama.cpp server**: the model it serves, how many slots are busy, and
  how fast it generates. ⚠️ Beta.
- **Stalwart**: the outgoing mail queue with why each message waits, and
  how many accounts and domains the server holds. ⚠️ Beta.
- **Umami**: visitors on each site right now, and visitors, views and
  bounce rate over the last 24 hours. ⚠️ Beta.

## 0.29.2 (2026-10-18)

Security fixes from a review of sign-in, sessions and the live stream.

### Security

- **A browser signed in at home stays marked as such.** The automatic
  sign-in on trusted networks marked only its first answer, so from the
  second request on such a browser could create an API token, link a
  sign-in provider or set a password: ways in from anywhere. The session
  now carries the mark, and creating a token and changing the password
  refuse it too.
- **Container log lines only for those who may read the log.** The board's
  live updates passed log lines to anybody who could look at the board: a
  guest, a view share, a kiosk display. They now need the same as the log
  routes: the right to act on the board and the Docker connection itself.
- **An example or blank `HEXDECK_SECRET_KEY` stops the start.** The TrueNAS
  example in the README set a fixed placeholder, and every session, kiosk
  and sign-in cookie is signed with a key made from it. A key under 32
  characters is warned about in the log; the README says how to make one.
- **A sign-in name with a colon** no longer fills the second-step or
  forgotten-password counter of another account.


## 0.29.1 (2026-10-18)

From nexdeck 0.41.4: a dropped board stays put, and nexpaper's last day to cancel.

### Fixed

- **A dropped board stays where it was dropped while the server is told.**
  On a slow server the row jumped back to its old place for a second or two
  and then over again. From nexdeck.

### Changed

- **nexpaper names a contract's last day to cancel** (nexpaper 1.4.0), beside
  the day it ends. From nexdeck.

## 0.29.0 (2026-10-15)

Quiet hours and a daily summary for every notification channel, a card that
says when it is green again, and nine integrations.

### New

- **Quiet hours for every notification channel.** What arrives in those
  hours waits and comes as one message when they end; a service that goes
  down still comes through, unless that is switched off too. Nothing is
  lost to a restart at night: the message is built from the notices.
- **A daily summary**, at the time a channel names: what is down, what is
  red on the boards its owner may see, and what happened in the last 24
  hours.
- **A card is green again**: a new event, said once after a red that was
  said.
- **PeerTube**: an instance's own videos, views, storage, users and
  followers, the reports waiting, and the videos published last. ⚠️ Beta.
- **Lemmy**: who was active today and this month, the users, posts,
  comments and communities, and what is hot in its communities. ⚠️ Beta.
- **Cronicle**: which scheduled jobs failed last time and why, what runs
  now, and a button to run an event. ⚠️ Beta.
- **GoatCounter**: visitors today and this week, the pages read most, and
  where visitors come from. ⚠️ Beta.
- **Keycloak**: who is signed in through which client, how many users a
  realm has, and the sign-ins that failed and why. ⚠️ Beta.
- **Matrix Synapse**: the users and rooms, the reported messages, and the
  servers it cannot reach. ⚠️ Beta.
- **InfluxDB**: whether it is healthy, which tasks failed on their last
  run and why, and the buckets with their retention. ⚠️ Beta.
- **Kodi**: what is playing and how far along, a button to pause or stop
  it, and how big the library is. ⚠️ Beta.
- **KitchenOwl**: what is on the shopping list, and the meals planned for
  the coming days. ⚠️ Beta.

### Security

- **Apprise 1.13.1.** Apprise up to 1.10 sent the auth headers configured for
  a notification service on to another site when that service redirected
  there (GHSA-856c-92hv-3vxx). Only an administrator's Apprise channel used
  it.

## 0.28.0 (2026-10-14)

Ten integrations, a secret key that can be changed without entering every
API key again, and nexdeck 0.41.3.

### New

- **A secret key can be changed without entering every API key again.**
  Set the new key in `HEXDECK_SECRET_KEY` and the old one in
  `HEXDECK_SECRET_KEY_PREVIOUS`: the next start moves every stored secret to
  the new key and says how many in the log. Then remove the variable.
- **A dial card can be drawn as its plain number.** NextDNS, Technitium,
  Pi-hole, AdGuard Home, Immich and Nextcloud storage and PeaNUT are dials
  by default; their View list now offers the number too, with the rows
  under it. From nexdeck.
- **OpenDTU**: the power of Hoymiles micro inverters now, the yield today
  and in total, and each inverter. ⚠️ Beta.
- **Tasmota**: a device's relays with a button to switch them, what it
  draws, and every sensor it reads. ⚠️ Beta.
- **aria2**: the downloads with their progress, the ones that failed and
  why, and a button to pause or resume. ⚠️ Beta.
- **Jenkins**: which jobs fail, what is building and waiting, the agents
  that are offline, and a button to build a job. ⚠️ Beta.
- **openHAB**: which Things are offline and why, the Items you pick with
  their state, and a switch for the Switch Items. ⚠️ Beta.
- **Fronius**: the solar power, the house, the grid and the battery as
  numbers or as a flow, and each inverter's state. ⚠️ Beta.
- **Pterodactyl**: the game servers, which run, what they use, and buttons
  to start and stop them. ⚠️ Beta.
- **mailcow**: whether every container runs, the mail waiting in the queue
  and why, the storage, and the fullest mailboxes. ⚠️ Beta.
- **BookStack**: how many shelves, books, chapters and pages the wiki
  holds, and the pages changed last. ⚠️ Beta.
- **rclone**: what the remote control daemon is copying now, how fast, how
  far along, and the last error. ⚠️ Beta.

## 0.27.0 (2026-10-13)

What nexdeck did in 0.41, taken over and fitted: an app catalog, a dial,
LED bars, seven segments or a chart for every number, and one bar for
every page.

### New

- **Every number card can be a dial, LED bars, seven segments or a chart.**
  Until now a dial was offered on a few cards only. Yellow and red lines colour
  the drawing and leave the card's status alone. "Empty at" sets where the
  dial and the LEDs start, and a chart says how far back it reaches: the last
  hour, six hours or a day. From nexdeck.
- **Apps set up once, placed on any board.** System › Apps keeps a catalog:
  an app with its name, icon, a line of description and every address it is
  reached by (through the proxy, over Tailscale, directly). An app tile follows
  one, so an address changed once is changed on every board, and it can open
  the home address in the trusted networks of System › Sign-in providers and
  the other one everywhere else. Deleting an app leaves its tiles standing on
  their own. The widget library lists the apps above the widgets. From
  nexdeck.

### Fixed

- **The iPad blur came back between pages.** Every page brought a bar of its
  own, and going from a board to the settings or from sign-in to a board took
  one down and put another up. There is one bar now, built once above the
  pages; it stands while a page loads and when one gives way to the next. On
  an iPad held upright, a crowded bar keeps the search clear of the bell, the
  board name on one line, and says when the row of pages scrolls. From nexdeck.

## 0.26.0 (2026-10-12)

What nexdeck did from 0.37 to 0.40, taken over and fitted: six integrations,
the installed app on an iPad without its blur, a board edited as YAML, and
mail that providers no longer drop.

### New

- **FortiGate, Papra, nexcanvas, nexbrand, nexpaper and nexdiary**, taken over
  from nexdeck 0.40.0 with their tests: a FortiGate's load, sessions,
  interfaces, IPsec tunnels and HA cluster, read only; Papra's documents; and
  four apps of the nex family. ⚠️ All beta.
- **JSON API value cards carry up to four badges** read from the same answer.
  From nexdeck.
- **The problems card says what is wrong and leads to the card.** "Jellyfin
  findings: 0 errors, 1 warning" becomes the first red and yellow rows of that
  card, and each row opens the card's own link. From nexdeck.
- **A board can be edited as YAML**, under its settings › File: whatever keeps
  its id keeps its row, its reachability check and the history of its bars.
  From nexdeck.
- **"Delete all" in the notices**, next to "Mark all as read", asks first and
  empties the list. From nexdeck.

### Fixed

- **In the app installed on an iPad, the top of the page stayed blurred.**
  iPadOS 26 blurs the top of an installed app unless a solid bar sits there;
  the bars are solid in the installed app now, stay on the page while a board
  loads, after a board is deleted and under dialogs, and the bar fits an iPad
  held upright. From nexdeck, which found it.
- **Some mail providers dropped HexDeck's mails silently.** They carried no
  `Date` and no `Message-ID`, which smtplib does not add; iCloud, Outlook and
  Gmail discard a mail without a date. Both are set now. From nexdeck.

## 0.25.1 (2026-10-12)

A security fix: update if HexDeck can be reached from outside your network.

### Security

- **An address on the home network was a header away.** The image started
  uvicorn with `--forwarded-allow-ips "*"`, so it took the client's address
  from `X-Forwarded-For` whoever sent it. With the automatic sign-in on trusted
  networks switched on, anybody who could reach HexDeck could claim a home
  address and be signed in as its account, and the count of failed sign-ins per
  address could be dodged the same way. uvicorn now believes no forwarded
  header; HexDeck reads `X-Forwarded-For` itself, only from the proxies in
  `HEXDECK_TRUSTED_PROXIES`. Behind a reverse proxy, name it there, or the
  automatic sign-in sees only the proxy's address.

## 0.25.0 (2026-10-11)

What nexdeck did from 0.31 to 0.36, taken over and fitted, and the follow-ups
of 0.24.0: two templates, a notification for any card that turns red, and
buttons on the pyLoad and slskd cards.

### New

- **Actual Budget, M3U Editor, nginx ignition and Reclaimerr**, taken over
  from nexdeck 0.36.0 with their tests. ⚠️ Actual Budget is beta.
- **Two board templates: Smart home and 3D printing.** Smart home puts
  Homebridge, ESPHome, Node-RED, Frigate and evcc on one board; 3D printing
  the Klipper printer through Moonraker next to Spoolman's filament.
- **"A card turned red" as a notification**, for every integration at once:
  an ESPHome device offline, a Node-RED flow held back, a maintenance item past
  due, Homebridge down. Only on the change, once an hour at most for each card,
  never in demo mode and never for the red a board already shows after a
  restart. Subscribe to it under the notification channels.
- **Buttons on the pyLoad and slskd cards.** pyLoad pauses and resumes its
  downloads, in versions with API keys and before them; slskd connects to
  Soulseek when it is offline and clears the finished transfers off its list,
  without touching a file.
- **authentik in one step.** Under System › Sign-in providers, the address of
  authentik and a one-time API token are enough: HexDeck creates the signing
  key, the provider and the application there and adds itself as a sign-in
  provider. The token is neither stored nor logged; a blueprint download does
  the same without one. From nexdeck.
- **Linking one's own account to a sign-in provider**, under Profile, through
  the provider itself. Before, signing in through a provider either made a
  second, empty account or was turned away.
- **Availability over the last 7 and 30 days** on app tiles and the status
  page, read from the outages, which are kept a year. A bar is green only from
  99.9 per cent. From nexdeck.
- **A sign-in provider can be changed in place**, instead of deleted and added
  again, which lost every linked account.

### Changed

- **New sign-in providers create no accounts on first sign-in** unless told to.
  Providers already stored keep their setting.
- **Changing a provider's issuer drops the accounts linked to the old one**,
  after asking with their number: a subject means something only at its
  issuer.
- **Mailpit, nexlore, nexpulse, nexsift, ReadMeABook, Real-Debrid, rTorrent
  and Speedtest Tracker** are upstream's newer versions: nexlore shows today's
  daily note and takes a line into it, Real-Debrid shows the data used and the
  hoster limits. Mailpit, ReadMeABook, Real-Debrid, nexlore and nexsift are out
  of beta on upstream's confirmation.
- **Twenty adapters this fork never changed are upstream's current files.**
  They had stayed at the version first copied: Plex and Jellyfin now show a
  series once in Recently added, at its newest episode, with how many are new;
  PeaNUT, Nexview, Docker and the others carry upstream's smaller fixes.
  Frigate is out of beta on upstream's confirmation.

### Fixed

- **The sign-in attempt could be replayed.** Its cookie is signed with a key of
  its own now, and a state is used up when it is checked, even when the code
  is then refused.
- **An empty variable in the compose file stopped the server.** With
  `HEXDECK_DEMO` left out of `.env`, the compose file handed over an empty
  value, which is not a boolean, and HexDeck refused to start. An empty
  variable now counts as not set.
- **Gatus offered "In and out, mirrored"** for its count of endpoints up and
  down, which is no traffic. A test now walks every card that offers the
  drawing and checks it names both rows; the FRITZ!Box rows got their names.
- **A card's buttons lay on its status dot and its beta mark** when hovered.
  In a card with a head they now stand in it, beside the dot; cards without a
  head keep the floating corner.
- **A group of app tiles held tiles four times as tall**, since the floor that
  keeps cards on a phone apart. A group of tiles, buttons and headings keeps a
  floor of one line again.
- **A network map shrank to an unreadable size on a phone.** The card measures
  itself and gives the machines under a node three, two or one column,
  whichever draws the map largest.
- **The chips under "In and out" cut off the upload** on a narrow card. The
  label gives way; the arrow and the number stay.
- **The top bar left the page while another board loaded**, and in the app
  installed on iPadOS 26 the blur came back over it and stayed. Both bars
  now stand in every state of the page, loading and failed included.
- **The weather chips lay over the temperature** on a narrow card of a wide
  screen, such as an iPad held upright. They follow the width of the card now.

## 0.24.0 (2026-10-10)

Twenty new integrations, each checked against the service itself wherever
it could run: eighteen of them answered from a real instance, local or
public, before they were written down.

### New

- **Caddy**: the sites it serves with what answers each, and the upstreams it
  proxies to with their active requests and remembered failures. ⚠️ Beta.
- **Memos**: the latest memos with their tags, pinned ones first, and the
  memos with tasks still to tick. ⚠️ Beta.
- **Mastodon**: your server with its active users and this week's posts, your
  account with followers and unread notifications, and the notifications
  themselves. ⚠️ Beta.
- **Spoolman**: the filament spools in use with what is left on each, the
  ones about to run out first. ⚠️ Beta.
- **Moonraker (Klipper)**: the job on the printer with its progress, layer and
  time left, the nozzle and bed temperatures, and the jobs before with how
  they ended. ⚠️ Beta.
- **UptimeRobot**: your monitors with the last day's uptime, the ones that are
  down first, and the incidents still open. ⚠️ Beta.
- **Jackett**: the indexers it serves the *arr apps, and which of them are
  failing and why. ⚠️ Beta.
- **slskd**: whether the Soulseek client is on the network, what it shares,
  and its downloads and uploads with their progress. ⚠️ Beta.
- **Ombi**: the requests waiting for approval, the latest requests and
  where each stands, and open issues. ⚠️ Beta.
- **Homebridge**: whether it runs, the state of each child bridge, and the
  plugins with an update. ⚠️ Beta.
- **pyLoad**: the download speed, the downloads running with their
  progress, and the links that failed with pyLoad's reason. ⚠️ Beta.
- **Trilium Notes**: how many notes, revisions and attachments it holds,
  and the notes changed last or found by a search of your own. ⚠️ Beta.
- **LubeLogger**: the vehicles in the garage and the maintenance coming
  due, the past-due reminders first. ⚠️ Beta.
- **MySpeed**: the last speed test against the speeds you expect, how many
  failed today, and the tests before. ⚠️ Beta.
- **ESPHome**: the devices of the dashboard, which are online, and which run
  firmware older than the dashboard's ESPHome. ⚠️ Beta.
- **Owncast**: whether your stream is live and since when, and with the
  admin password the viewers and what is being sent. ⚠️ Beta.
- **Garage**: the S3 cluster's health, its nodes and their free space, and
  each bucket's objects and size. ⚠️ Beta.
- **Readeck**: how much of the reading list is left unread, the latest
  bookmarks, and the ones that failed to save. ⚠️ Beta.
- **Node-RED**: whether the flows run, the node types they are missing, and
  each flow with its nodes. ⚠️ Beta.
- **Wiki.js**: how many pages, users and tags it holds, whether an update is
  out, and the pages changed last. ⚠️ Beta.

## 0.23.1 (2026-10-08)

Three things seen on a real board the day 0.23.0 came out.

### Fixed

- **A value card broke its number in two.** "535.7 KB/s" on a FRITZ!Box card
  two columns wide came out as "535.7 KB/" with the "s" on the line below.
  The number stays on one line now and shrinks a little on a narrow card.
- **Italian called the cards "schede"**, which are the tabs, in the settings
  of the group and tabs cards, and the board "bacheca". They read "Card
  contenute" and "Card affiancate" now.
- **The card settings named the basics in English**, "Basics · Gruppo", in
  every language. The name is translated now, as are Calendar, Notepad,
  Projects, Weather and Public address.

## 0.23.0 (2026-10-08)

The drawings of 0.20.0 and 0.21.0, looked at on a screen for the first time:
a demo board with each of them, on a desktop, a tablet and a phone. And GitLab,
Alertmanager and Cloudflare.

### New

- **GitLab**, on GitLab.com or a GitLab of your own: the project with the last
  pipeline on its default branch and what is open, the pipelines with how
  each ended, and the merge requests with what still stands between each and
  its target, a conflict marked. The token goes in as `PRIVATE-TOKEN`, and a
  public project on GitLab.com needs none. ⚠️ Beta until somebody has seen it
  answer a GitLab of their own.
- **Alertmanager**: what is firing with the critical alerts first, what is
  silenced, and the silences with what they match and when they end. Only
  the version and the cluster are read from its status, never the
  configuration with its secrets that the same answer carries. ⚠️ Beta.
- **Cloudflare**: whether each tunnel reaches the edge and through which data
  centres, the zones with a paused or moved one marked, and the requests and
  security events of one zone over the last 24 hours. ⚠️ Beta.

### Fixed

- **"In and out, mirrored" did nothing.** The choice was offered on every card
  with a traffic pair, and no step between the service and the board took it:
  the card stayed what it was. It now draws, and a FRITZ!Box, whose rows do
  not say which metric they are, shows its two numbers under the drawing
  instead of a dash each.
- **A group said its title twice**, once on the card and once on its own
  header. The card's is gone; the group's carries the fold and the count.
- **A group on a phone drew its cards over one another.** They wrap to one a
  row there, inside a box only as tall as the wide board made it. Each card
  now keeps a floor of height, and the box scrolls.
- **The network map let a long detail run past its box**, as with a switch
  and its clients. The line is cut to what fits.
- **The search box on a tablet** ran its placeholder over three lines. It
  stays on one and is cut short.
- **A keyboard could not see which field it was in.** The search card and the
  player's library showed nothing when the keyboard reached their search
  field, and the notepad and the phone's page picker had switched their focus
  outline off. All four show the accent ring now.

### Changed

- **The image build's actions are pinned to a commit.** The job that
  publishes the image used five docker/* actions on major tags, which whoever
  controls those repositories can move. Each is pinned to the commit its tag
  pointed at, so what runs is the same and can no longer change underneath.
- **Pull requests no longer cancel each other's tests.** The workflow held
  every run to one at a time, and GitHub keeps only one waiting: a second pull
  request cancelled the first one's tests before they started. Only the image
  build is held to one at a time now.

### Documentation

- **The README's pictures are new**, taken from this version in demo mode.
  They were from 0.17.0, before the host card, the status page, the updates
  list and the drawings. Two are added: a page of the drawings and a page with
  the machine, its problems and its updates.

## 0.22.0 (2026-10-06)

### Changed

- **The ten adapters this fork wrote are out of beta.** AMP, ProxMenux Monitor,
  UrBackup, Kubernetes, Minecraft, Steam, Shelly, NetBird, OpenWrt and
  Elasticsearch were confirmed against live instances on 2026-10-06. Beta here
  means "nobody has seen it answer", and it comes off for that reason alone;
  the guard that holds the list says whose confirmation it is.

## 0.21.0 (2026-10-05)

A card that holds other cards, a map of what hangs on what, and Spanish.

### New

- **Tabs and groups.** A tabs card shows several cards in one, a tab each, and
  can turn them by itself; a group is a titled box that holds cards side by
  side, folds away in your browser alone and moves as one. The cards picked
  leave the grid and live inside the holder; removing it brings them back. A
  `cards` field in the holder's settings ticks the cards of that page, in the
  order they will appear.
- **A network map.** The `topology` drawing, with upstream's newer Proxmox and
  UniFi: each device hung under the one it uplinks to, with its clients and how
  it stands.
- **Spanish**, throughout: 1008 interface keys and the server's own texts,
  which is every adapter name, field label and help sentence. Upstream's
  Spanish covered what upstream has; the 421 strings this fork added were
  translated here. It is under the same guards as German and Italian, so a
  text added without its Spanish fails the build.

### Changed

- Upstream's newer Proxmox, UniFi, evcc and Tautulli came over with the
  drawings they ask for.

### Dependencies

- **source-map-js to 1.2.2** in the frontend lockfile, transitive, for an
  event-loop denial of service through indexed source-map section offsets. The
  advisory landed between the local run and the release build, which is what
  that step is for.

## 0.20.0 (2026-10-05)

Five drawings taken over from upstream, and the fork's relationship with
upstream settled in writing.

### New

- **A heading card.** A title across the page, a line, or both, to split a
  board into sections. It has no ground of its own: it stands between the
  cards rather than among them.
- **The status page as strips.** One wide strip of availability bars per
  service instead of rows with a small strip each: the look of a public status
  page, and what reads from across a room. Under the card's *Look*.
- **In and out, mirrored.** A card that records a pair of metrics named like
  traffic (`wan_down` and `wan_up`, `rx` and `tx`, and three more pairs) can
  draw them on one axis, in above and out below, instead of two lines that
  cross because they live on scales a hundred times apart.
- **The energy flow and the heatmap**, with upstream's newer evcc and
  Tautulli: where the power goes round a house, and thirteen weeks of days as
  squares.

### Changed

- **nexdeck takes no pull requests.** Its author said so plainly, and that the
  fork is welcome to keep taking what is useful under the AGPL. So the
  relationship is one way now, and NOTICE.md says it: this fork takes from
  nexdeck and names what it took, and sends nothing back. The TrueNAS work of
  0.16.1 was contributed before that and remains the one exception.
- **About "nexapps" in the contributor list.** 103 commits of this history are
  DerKezorm's own, from before he rewrote nexdeck's history, and they carry an
  author address that GitHub maps to an unrelated account. The history is left
  as it is rather than rewritten, because that would change every commit and
  every tag of a published repository; NOTICE.md carries the correction
  instead.

### Still behind upstream

`tabs`, `group` and `topology`, which are a feature rather than a drawing: a
card that holds other cards, and the `cards` field type they need.

## 0.19.0 (2026-10-05)

Twenty-three adapters taken over from upstream, NetBird, and a weekly job that
says what else upstream has.

⚠️ **About the numbering.** This changelog carries nexdeck's history up to
0.16.0 and HexDeck's own from 0.17.0, and from here the two cannot be compared:
nexdeck is at 0.30.0 with its own releases, and these numbers are this fork's.
A HexDeck version being lower than a nexdeck version says nothing about which
contains what.

### Taken over from upstream

- **Twenty-three adapters, with their tests.** Arcane, Dockhand, FileBrowser
  Quantum, FreshRSS, IMAP, Linkding, Mailpit, NeutArr, nexbeat, nexcrate,
  nexlore, nexsift, nextrmnl, OctoPrint, openmediavault, Pangolin, PatchMon,
  Qui, ReadMeABook, Real-Debrid, rTorrent, SNMP and Tracearr, as upstream wrote
  them: 432 tests, the fixtures they read, their rows in the adapter document
  and their German and Italian texts. With them came the `nexcrate` pairing
  route, `pysnmp`, and the `bars` flag on `WidgetType`.
- **A Homarr config that names openmediavault** now makes a connection out of
  it instead of warning that the service has no equivalent here.
- ⚠️ Twelve of the twenty-three are out of beta because **upstream** confirmed
  them against a live instance. This fork has not seen them; the guard that
  holds that list says so, and the badge in the interface cannot.
- ⚠️ Seven adapters this fork wrote first exist upstream as well, written
  independently: NetBird, Kubernetes, Minecraft, UrBackup, the public address,
  Elasticsearch and OpenWrt. The fork keeps its own, which its tests cover.

### New

- **NetBird**, cloud and self-hosted: the mesh with the logins that have run
  out and the machines waiting for approval, the machines themselves with what
  needs attention first, and the setup keys, where one that still works but not
  for much longer is worth a colour. The token goes in as
  `Authorization: Token nbp_...`, which is the one detail that is easy to get
  wrong.
- **Following upstream without merging it.** A weekly workflow counts the
  commits nexdeck has that this fork does not and keeps one issue up to date
  with them, split into the adapters upstream owns and the files this fork has
  rewritten. It merges nothing and opens no pull request.

### Still behind upstream

The renderers nexdeck added after 0.15.0 — `strips`, `inout`, `flow`,
`heatmap`, `tabs`, `group` and `topology` — and the `cards` field type. No
adapter in this release needs them. The `bars` flag is accepted and inert for
the same reason: the rule behind it lives on each adapter, and the ~140
adapters shared with upstream carry it only in upstream's newer copies.

## 0.18.0 (2026-10-05)

Eleven integrations and nine cards more than 0.17.0, and every one of them is
something this fork wanted rather than something upstream had. The release also
carries two fixes that made correct configurations look broken.

### New integrations

- **ProxMenux Monitor** for what the Proxmox API does not carry: ten categories
  of health check with a reason in words, the physical disks with their SMART
  verdict and temperature, the node's sensors, and its guests. Read-only, with
  the API token the monitor mints for exactly this.
- **AMP (CubeCoders)**: every game server instance of every target in one list,
  one server's processor, memory and players, and start, stop and restart from
  a row. An installation without a controller is itself the game server and is
  read that way.
- **Kubernetes**, with a `view` role and nothing more: nodes, pods that are not
  running, deployments short of replicas, and usage where metrics-server
  reports it.
- **Minecraft**, by the ping its own client sends, Java over TCP and Bedrock
  over UDP. No plugin, no account, and no credential exists in either protocol.
- **Steam**: the state of an account, the games of the last fortnight and the
  size of the library.
- **Shelly**, on the local network and never through their cloud: power now,
  the energy counter, the temperature, and a button that switches the relay.
- **OpenWrt**, over `/ubus`, the same bus LuCI talks to: load, memory, uptime,
  the WAN address and the stations on each radio.
- **UrBackup**: the last backup of every client, who has fallen behind, the
  storage in use, and a backup that can be asked for from a row.
- **Elasticsearch and OpenSearch**: the colour the cluster gives itself, its
  shards, and its indices by size and health.
- **Your public address**: what the line shows to the world, from one keyless
  service once an hour, and a word when it changes.
- **YouTube, from your subscriptions**: the channels an account follows and
  their newest videos.

### New cards

- **Host**: processors, memory, swap, load, uptime, the warmest sensor and one
  file system, read straight out of `/proc` and `/sys`. Mount them under
  `/host` and the card reads the machine; without the mounts it reads the
  container and says so on its face.
- **Updates**: one list of what has a newer version, merging What's Up Docker,
  Cup and Watchtower with the releases of the repositories you follow and
  HexDeck itself. A source that will not answer becomes a line of warning
  rather than an error that takes the card down.
- **Status page** and **Notices**: every reachability check in one list with
  its latency, availability bars and uptime, and the notices HexDeck has sent.
- **To-do**: a list kept on the server, the same on every screen, which
  everyone who may see the board can tick where the card says so.
- **Value by place** (Homebox): what the things in each location are worth, or
  under each tag, largest first with a share of the whole.
- The **calendar** keeps the time of day, sorts inside a day and can leave out
  what is already over.
- The **notepad** can be written in by everyone who may see the board.
- The **version** is in the account menu and under both settings navigations,
  with a link to the releases when a newer one is out.

### Dependencies

- **PyJWT to 2.15.0** (thirteen advisories, among them empty HMAC keys being
  accepted and a claim-verification bypass through a reused options dict) and
  **oauthlib to 4.0.0** (a JSONP injection and a timing attack in the PKCE
  comparison). oauthlib is nobody's choice here: it arrives through apprise, by
  way of requests-oauthlib, and is pinned so that it cannot drift back.
- **brace-expansion, DOMPurify, fast-uri and serialize-javascript** in the
  frontend lockfile, all transitive, all denial of service or cross-site
  scripting.

### Fixed

- **Homebox could not work at all on 0.25 and older**, which has no API keys:
  that address is simply not a route there. Those installations now sign in
  with an account. The item export also moved from `/items/export` to
  `/entities/export` in 0.26, and only the new address was called, so an older
  Homebox answered 404 and the card blamed the URL. Both are tried now, and a
  refusal repeats what Homebox itself said, which tells a proxy eating the
  header apart from a key the installation does not know.
- **A logo that the icon collections carry only as a PNG** drew the grey box
  that means "no such logo", because every logo address the interface builds
  ends in `.svg`. The proxy falls back to the PNG.
- **TrueNAS live numbers**: the realtime subscription's events carry the
  argument in their name, so the card never matched them and showed nothing.
- **A percentage row of a stats card is a bar and nothing else.** The sparkline
  that took its place after a few minutes read as a hundred per cent.

## 0.17.0 (2026-09-22)

The first release of HexDeck, a fork of nexdeck 0.16.0. It keeps the engine
that collects every service once and pushes what changed to every browser, and
adds what a lab that is run and built at the same time needs. Upstream's
0.16.1 TrueNAS work is in here as well.

### New

- **The board fills the screen.** Each board chooses 12, 24 or 36 columns, a
  width (1480 px, the whole screen, or a number of pixels) and whether the rows
  stretch so the page fills the window without scrolling. Boards from before
  keep their twelve columns and look exactly as they did.
- **Projects, milestones and items,** kept in HexDeck itself. A roadmap card
  draws them on one line with the late ones red and the imminent ones yellow, a
  project card shows one project's state, an items card what to tick off.
  Projects are made from the cards themselves or under Settings, Projects.
- **Maintenance that comes back.** An item takes a due date and an interval:
  test the backup restore every 30 days, renew the certificate every 90. Tick
  it and it returns with its next date, counted from the date that was due;
  what is due or late is announced once a day through the notification
  channels.
- **Templates to start from.** Five ready-made boards (homelab overview, media
  stack, Proxmox rack, network, projects). Each placeholder connection is
  mapped to one of yours; one left out takes its cards with it.
- **Import from Homepage or Homarr.** Their files become a board: groups and
  categories become pages, services become tiles, and a service those
  dashboards read becomes a connection and a card. The plan is shown first,
  with what is missing and what has no equivalent here.
- **Themes to share.** Nord, Catppuccin, Gruvbox and Dracula ship with it, each
  in both brightnesses and checked for contrast; a theme is fifteen colour
  tokens as JSON, exported to share and pasted to take over.
- **No sign-in at home.** Name the networks of the house and one account, and a
  browser from there is signed in without a password; everywhere else the
  sign-in page stays. Signing out on purpose holds it off until the next
  sign-in.
- **A notepad card,** typed into on the board itself, and one that anyone who
  may see the board may write in, for a shared list at home.
- **GitHub, properly.** Issues, pull requests with their review state, workflow
  runs and milestones, from a list of repositories or from a project's linked
  ones. Answers are kept with their ETag, so the sixty requests an hour GitHub
  allows without a token go a long way; a token makes it five thousand.
- **Italian,** next to English and German, throughout.
- **Arranging a board:** Ctrl+Z puts the last arrangement back, *Tidy up* puts
  every card in reading order, Shift and a click select several cards to move
  together, four preset sizes sit behind a button on every card, and a card
  moves to another page — or to another board — from its own menu.
- **A history for every number.** A card that shows a number keeps it even when
  its adapter declares no metric, and draws it behind the number.
- **Leaving demo mode takes the demo with it:** the invented connections, the
  cards that read them and the boards that were nothing but those.
- **A password reset from the shell**, `python -m app.tools.reset_password
  <user>`, for the day the administrator's password is gone.

### Changed

- **A look of its own:** hexagons, one blue, opaque panels, a quiet
  tessellation behind them, in dark and light.
- **TrueNAS sends no REST call where it has the current API** (from nexdeck
  0.16.1, measured on 25.10.7 by DerKezorm): TrueNAS counts every REST call in
  an alert on the NAS, and TrueNAS 26 removes the API. Its system card shows
  the CPU usage and the memory in use that TrueNAS itself shows, read from the
  live statistics.
- **A percentage row of a card is a bar and nothing else.** The sparkline used
  to take the bar's place once a few samples had come in, and read as a bar at
  a hundred per cent.
- **Appearance and language moved into the account menu**, so the bar keeps
  only what is looked at all day.

### Fixed

- **Changing a board's columns no longer scatters the cards.** Three things at
  once: a layout event that arrived before the settings, the page reading the
  columns from the settings sheet's preview, and the grid being handed a new
  layout with the old column count for one render.
- **A page's layout version is carried along after every save**, so the next
  save is not refused as "changed by somebody else".
- **The card that fills the screen stops at the window's edge**, instead of
  eight to eleven pixels past it.

## 0.16.0 (2026-09-19)

### New

- **nexpulse.** The speed test tracker of the nexapps family, read through its
  API keys. Five cards: **Latest result**, download, upload, ping and jitter
  of the newest test, a running test live as it happens, and yellow when
  nexpulse finds the line below the plan set there; **History**, download and
  upload or ping idle and under load over 24 hours to 90 days, as a line or as
  bars, a failed test drawn as a gap; **Period summary**, average, median,
  lowest or highest over a period with the tests that failed or fell below the
  plan; **Recent tests**, failed ones red, those below the plan yellow;
  **Latency under load**, how much the ping grows while the line is busy,
  graded A+ to F on the steps the Waveform bufferbloat test uses. When the
  newest test failed, the latest result says its numbers are from the test
  before. A key that may also start tests adds a button to test now, on the
  card and for a button card, and it always names the source it tests with.
  What a key may do comes from nexpulse's `/api/v1/me` (0.1.1); a key that may
  only read gets no button, and the connection test says which of the two it
  is. nexpulse 0.1.0 cannot say: there the button is shown, a key that may
  only read is told so when it presses it, and the connection test asks for
  the update. nexdeck never sends a request to find something out that could
  start a test. Every card and the button ran against nexpulse 0.1.0 and
  0.1.1, so the integration starts without the beta badge.

### Changed

- **A button pointed at an action that needs no target says so.** Its target
  list read "This connection offers nothing to pick here" in yellow, which
  looked like a fault; it now reads "Nothing to pick, it acts on the whole
  connection".

## 0.15.1 (2026-09-18)

### New

- **Frigate: a camera's latest picture, today's detections and a health
  card.** Asked for in issue #1. The camera card shows the latest picture of
  one camera, fetched through nexdeck every few seconds. Today counts what was
  detected since midnight, by kind, for one camera or all of them. Health
  stays empty while everything runs and names a camera that delivers no
  frames, frames dropped because detection cannot keep up, a detector slower
  than 100 ms a picture, and recordings above 90% of their disk. The
  detections card shows each detection's thumbnail. Pictures are fetched
  through the server by those two paths only, never by any other address of
  Frigate. Written against Frigate's API documentation, so Frigate stays beta.
- **The board says when demo mode is on.** Demo mode for everything, which the
  setup wizard's demo board switches on, shows invented data on every card,
  also for connections added later, while the connection test asks the real
  service. A green test beside cards with sample data sent one reporter
  looking for a bug in an adapter (issue #2). The board now carries a line
  while demo mode is on, with the way out for administrators, and a passed
  connection test turns yellow and says the cards still show invented data.
  Where `NEXDECK_DEMO` holds demo mode, the switch in the settings is locked
  and names the variable, because switching it off there changed nothing.
- **The row of small figures under a card wraps on a tall card.** From three
  rows up it takes a second line instead of scrolling sideways, where values
  sat out of sight. A smaller card keeps the sideways row: wrapping there
  printed the number, the title and the figures over each other on a phone.

### Fixed

- **Frigate lists its cameras on current versions.** Newer Frigate keeps the
  cameras under their own key in `/api/stats`, and the card still read the old
  layout: it showed "cameras" and "embeddings" as two cameras at 0 fps and
  missed the real one. Both layouts are read now. Reported as issue #1.
- **Frigate detections show how sure Frigate was.** Newer Frigate leaves
  `top_score` empty and keeps the number under `data`, so every detection read
  0%. A detection without a number shows none. Reported as issue #1.
- **Nomad no longer shows healthy jobs as failed.** The job summary's Failed
  and Lost are a tally that never goes down, even after the allocations behind
  it are gone: a healthy OpenBao read three failed beside one running. The
  jobs and cluster cards now count allocations that failed or were lost, that
  Nomad still wants running and that nothing has replaced. Measured on the
  reporter's cluster, issue #2.
- **Radarr's upcoming card shows the next release.** It took the digital
  release whenever a film had one, so a film listed for its physical release
  in four days read as a digital release a month ago. It now shows the next of
  the three dates and names it: in cinemas, digital or physical. Reported as
  issue #8.
- **The setup wizard names the right place to switch demo mode off**, System >
  Integrations.

## 0.15.0 (2026-09-18)

### New

- **nexmail.** The mail client of the nexapps family, read through the API
  keys nexmail 0.17.0 brings. Two cards: **Unread mail**, the total in the
  inbox and one row per mailbox under it, where a mailbox whose mail server
  rejects the stored password is marked red, because its number is from
  before; **Latest mail**, sender and subject of the newest messages, unread
  ones in bold, and each row opens the message in nexmail. Both pick their
  mailboxes from the ones shared on the key, all of them by default. A key
  that may only read counts gets no list card: the library says so instead of
  adding one that could only show a hint. Every refusal of nexmail, a missing
  or revoked key, API keys switched off by the operator, a mailbox taken off
  the key, reads as what to do about it. Only reads; the text of a message
  never reaches nexdeck. Both cards ran against nexmail 0.17.0, so the
  integration starts without the beta badge.

## 0.14.2 (2026-09-18)

### Changed

- **TrueNAS is out of beta.** Every card was run against a TrueNAS SCALE
  25.10.7, with a read-only administrator's key and a full one, over https and
  http.

### Fixed

- **One part of Unraid that cannot be read no longer empties every card.** The
  cards asked Unraid for the system, the metrics, the array, Docker and the
  VMs in one GraphQL query, and all five are non-null fields in Unraid's
  schema: an error in one of them, such as a switched-off VM service or a key
  without permission for Docker, nulls the whole answer, and every card of the
  connection showed the same error. Each part is now asked for on its own and
  each card reads only what it shows. A part that fails leaves a question mark
  where it belonged, and the connection test names what it could not read.

## 0.14.1 (2026-09-18)

### Fixed

- **TrueNAS works with a read-only administrator's key.** The cards read
  TrueNAS through its REST API, which is deprecated since 25.04, and on 25.10
  it answers a Read-Only Administrator's key with 403 for everything, so the
  integration wanted a full administrator for three cards that only read. With
  an `https://` address nexdeck now speaks TrueNAS' current API, JSON-RPC over
  a WebSocket at `/api/current`, where that key reads the system, the pools
  and the alerts. Over `http://` it stays on the REST API, and when that
  refuses the key the message says to switch to https: TrueNAS revokes a key
  for good the moment it arrives over a plain WebSocket, so nexdeck never
  sends it there. A TrueNAS without the current API, before 25.04, is asked
  through the REST API as before. Tested against a TrueNAS 25.10.7. Reported
  as issue #4.
- **TrueNAS alerts show their day.** The alert list cut the first ten digits
  off a millisecond timestamp and showed `1788181994` where the date belonged.
- **Jellystat's most watched card shows titles again.** Jellystat 1.1.12 wants
  to know whether it is asked for films, shows or music and answered a call
  without that with HTTP 503. The card has a choice for it now; the default
  asks for all three and marks each row with its kind. Reported as issue #7.
- **The pfSense connection test no longer fails while the cards work.** It
  asked the REST API package for `/status/system/version`, which the package
  never had; the version sits at `/system/version`. Reported as issue #5.
- **The pfSense system card shows the temperature.** The package calls the
  field `temp_c`, and the card looked for `temp` and showed a question mark.

## 0.14.0 (2026-09-17)

### New

- **Nomad.** HashiCorp's orchestrator, the lighter answer to Kubernetes and
  the one homelab scheduler whose workloads nexdeck could not see: the Docker
  card looks at one engine, and Nomad hands its containers to whichever client
  has room. Three cards: **Jobs**, every job with its state and how many
  allocations run, the troubled ones first; **Nodes**, the clients with their
  state, whether one is draining, and how much of each is allocated;
  **Cluster**, the counts in one number. A job can be stopped from the card,
  and a service job's task group can be scaled up or down by one, which is
  what a GPU job that only runs when it is needed asks for. The count is read
  at the moment the button is pressed, not taken from the card, so scaling
  down from a group whose allocation has died does not ask Nomad for minus
  one. A cluster without ACLs needs no credentials; with them, an ACL token.
  Asked for as issue #2.
- **A node's load is what is allocated, and the card says so.** Nomad's server
  API has no live CPU or memory reading; that sits behind every client's own
  address, one request per node. The nodes card adds up what the allocations
  reserved instead, and where the token may read only one namespace it shows
  no share at all rather than one namespace's share of a node, which would be
  a number that looks right and is a fraction of the truth.

### Fixed

- **Frigate takes a user and a password.** Frigate answers on two ports: 5000
  is the internal API that needs no account, and 8971 is the authenticated
  one, which is the port a reverse proxy in front of Frigate uses. The card
  only ever had an address, so an installation on 8971 got "the service
  rejected the credentials, check the API key or the password" and no field to
  put either in. It signs in at `/api/login` now and carries the token Frigate
  hands out, asks again once when a token is turned down, and where Frigate's
  own authentication is switched off it says that instead of blaming the
  password. A refused sign-in is remembered for a minute, because Frigate
  rate-limits failed logins per address and a board with three Frigate cards
  would otherwise lock the operator out of Frigate's own login page. Reported
  as issue #1.
- **The Frigate connection test counts what the cards count.** It had its own
  shorter list of names to skip and counted `detection_fps`, a number, as a
  camera, so it promised one camera more than the cards then showed.

## 0.13.0 (2026-09-12)

### Security

- **Apprise channels are for administrators only.** Apprise follows redirects
  in its own HTTP library, where no address check reaches, so a member's
  channel could ask what listens beside the server. Members no longer see the
  kind and cannot add or change one, and an Apprise channel a member set up
  earlier refuses to send. `localhost` and the names under it now count as
  loopback for members.
- **Uploads are served to a session or a kiosk display only.** The running
  number in their address made every picture of every account countable
  without signing in. They are cached privately now.
- **Addresses a member typed are checked on every redirect.** RSS cards and
  HTTP reachability checks follow redirects through the member rule, and the
  Wake-on-LAN card checks its host and its broadcast address.
- **Connections no longer share cookies.** The collector used one client for
  every connection, so a session one service had set went along with the next
  request to the same host: on What's Up Docker a wrong password got in. Only
  the connections that sign in with a cookie keep one, each for itself.
- **A kiosk token leaves the address after the first load.** The display keeps
  it itself, a reload of `/k` comes back in, and the page a kiosk link opens
  is sent with `Referrer-Policy: no-referrer`, so the token no longer lands in
  proxy logs. Displays that are already on the wall move over at their next
  load.
- **A revoked kiosk link or permission reaches open streams.** The board
  stream, the log stream and the video relay ask again at least every 25
  seconds whether the viewer may still be there.
- **Refresh now asks a service at most once per five seconds for each card.**
  Presses inside that gap get the answer of the first one; before, whoever
  could act on a board could send the server at a service as fast as it
  answered.
- **The test button of a channel takes five presses per account in ten
  minutes.**
- **A restore refuses archive names like `avatars/..` before anything is
  replaced**, a Web Push subscription moves to another account only with the
  same keys, and a `secret.key` from before 07.09.2026 is narrowed to 0600
  when it is read.

### Changed

- **`NEXDECK_URL_BASE` is gone.** It only ever moved the cookie paths; the
  interface never knew a sub path, so setting it left a page that did not
  load. An installation that set it runs under `/` again.
- **The public address is read in one place:** the address under Settings >
  Address, else `NEXDECK_PUBLIC_URL`. Web Push and the rescue link read only
  the environment variable, so an address set in the interface signed push
  messages as `mailto:admin@localhost`.
- **A fresh database starts at the newest schema** instead of running every
  migration over the tables it has just built.

### Fixed

- **A message on a live board closes by itself again.** Every card answer
  started its five seconds over.
- **The "what is new" window closes at once**, also with the server gone or
  the session expired.
- **A board file or an import with an unreadable layout is refused before the
  old cards are deleted**, and provisioning rolls back when a file fails
  halfway.
- **The problems card names a tile whose reachability check fails**, instead
  of a red tile next to "Everything is fine".
- **A backup leaves the chart history out**, as it always meant to; it named a
  table that does not exist.
- **The command bar keeps the keyboard inside while it is open**, and six
  fields that only a placeholder named carry a label for screen readers.
- **Testing a saved connection answers an unreadable key or a crash with a
  message**, not with a bare 500.
- **The Web Push key pair is made once**, also when two browsers switch Web
  Push on at the same moment.
- **Two routes answer 404 instead of 500 when a card's page is gone.**
- **A refused address reads as one sentence**, without a double space.

### The test bench

- **`backend/tools/ci_local.py` runs the CI set on your own machine**, read
  from the workflow itself: installs only with `--install`, the version check
  with `--tag`, and a condition it does not know stops it.

## 0.12.1 (2026-09-12)

### Fixed

- **The buttons on every card are flat again.** Refresh, link, settings and
  remove sat in a frame at 32 pixels instead of as flat 24 pixel icons. The
  same held for the close buttons of dialogs, the buttons in the notices and
  the board's toolbar in edit mode.
- **A password no longer runs under the button that shows it.** The field kept
  no room for the button, so a long password disappeared behind it.
- **Sizes, borders and colors written on single elements apply again, 90
  elements in all.** Among them the sign-in buttons, the round wake button,
  the top bar and the phone's tab bar, which had borders at their edges, and
  the warning chip on the backups page, which was grey. nexdeck's own styles
  stood outside Tailwind's cascade layers, where a rule beats every utility on
  the same element; they now sit in a layer, and a test fails when a rule
  leaves it.

## 0.12.0 (2026-09-12)

### New

- **20 new integrations, each measured against a running instance before it
  was written.** All of them start out of beta: every card and every action
  was run against the service in throwaway containers, and the tests carry the
  answers that came back.
- **Backrest:** every backup plan with its last backup, how much it holds and
  why it failed, failed ones first, and how many plans are fine and when the
  last good backup ran. A backup can be started from the card.
- **Blocky:** whether blocking is on, the queries of the last 24 hours and the
  share blocked, with a button to pause blocking for five minutes, and the
  domains blocked most often.
- **BookOrbit:** the books being read with how far along they are, what came
  into the library last, and the number of books and authors.
- **Gatus:** every endpoint with its last response time and why its last check
  failed, down ones first and then those that failed within the last 20
  checks, and how many endpoints are up and down.
- **Ghostfolio:** what the portfolio is worth with today's change and the
  change since the start, and every holding with how it moved today.
- **Homebox:** how many things the inventory holds and what they are worth,
  and the warranties that end soon or just ended.
- **Komodo:** every stack and deployment with its state and server, troubled
  ones first, and an overview of how many stacks and deployments run and how
  many servers answer. A stack can be restarted from the card, and the card
  waits for Komodo's own result.
- **NetAlertX:** new devices on the network with a button to mark each as
  known, the devices that went offline, and an overview of online, new and
  offline devices.
- **Netdata:** raised alerts on every node with the critical ones first, the
  load of each node with its state and worst alert, and an overview of raised
  and critical alerts.
- **Ollama:** the models loaded right now with the memory each one takes, the
  installed models with their size on disk, and a button that unloads a model.
- **Open WebUI:** who has an account and who waits for approval, how many were
  active in the last three minutes, and the models it offers with their
  connection.
- **PhotoPrism:** how many photos and videos the library holds and how many
  are in review, the latest additions, and a button that indexes the
  originals.
- **Pocket ID:** who signed in lately, how and from where, and an overview of
  users, administrators and disabled accounts.
- **Sportarr:** the monitored sports events of the next days, the ones that
  took place without a file, and how many leagues there are.
- **Tandoor Recipes:** the meal plan for today and the next days with the time
  of each meal, and the shopping list with a button to tick an entry off.
- **Tube Archivist:** the videos waiting in the download queue with a button
  that starts them, how far a running download is, the videos downloaded last,
  and how many videos and channels the archive holds.
- **Wallos:** the next payments of the active subscriptions with their price,
  and what falls due this month and next.
- **Watchtower:** how many containers the last update run updated and how many
  failed, and when it ran, with a button that starts the next run. Built for
  the maintained fork nickfedor/watchtower.
- **What's Up Docker:** which containers run an image with a newer version,
  the biggest step first and the containers WUD could not check after them,
  and how many updates are waiting. A container WUD has a Docker trigger for
  can be updated from the card, and WUD can be told to check again.
- **Zabbix:** open problems with the most severe first, their hosts and a
  button to acknowledge each, and an overview of open, high or worse and
  unacknowledged problems.

### Found while measuring

- **A fresh Backrest answers everyone.** Its configuration came back without
  any credentials until a user was added, and once a repository is added that
  configuration carries the repository password in plain text. A wrong
  password is answered with the same words as no password at all.
- **Backrest's dashboard knows that a backup failed, but not why.** The reason
  stands only in the backup's operation, so nexdeck asks for it for failed
  plans alone. A backup whose request nobody waits for any more still runs to
  its end.
- **Blocky's numbers exist only with statistics switched on.** `/api/stats`
  keeps a rolling 24 hours in memory and answers 503 "statistics are disabled"
  unless `statistics.enable: true` is set; a restart starts it from nothing.
- **Pausing Blocky answers with an empty 200.** `GET
  /api/blocking/disable?duration=5m` says nothing in its body, and POST gets
  405, so the card asks for the blocking status afterwards to know it
  happened.
- **Blocky's API has no sign-in at all.** A made-up token gets the same answer
  as none, so whoever reaches Blocky's HTTP port may pause blocking.
- **BookOrbit has no API keys and allows five sign-ins a minute.** The sixth
  sign-in inside a minute got 429 Too Many Requests. The token lasts fifteen
  minutes, so the card keeps it and signs in again only when it runs out or is
  refused.
- **BookOrbit's own dashboard widgets lag behind.** Progress saved a second
  ago was on the continue-reading shelf at once and in the "currently reading"
  widget only two minutes later; the library overview and the yearly count are
  kept for five. The cards read the shelves.
- **Gatus hands out uptime without a password.** With basic authentication
  switched on, the list of statuses asked for it, while the raw uptimes, the
  raw response times and the configuration address answered anyone.
- **Gatus gives durations in nanoseconds and leaves an endpoint out until its
  first check.** A check can fail with status 200 when its response time
  condition does not hold, and after a restart an endpoint whose host did not
  resolve was missing from the list for more than ten seconds.
- **Ghostfolio's day change is wrong for a short while after an import.**
  Twenty seconds after three purchases were imported, yesterday's point still
  stood at the amount invested and "today" read +40.6%; thirty seconds later
  it read +1.25%. The card shows "?" while yesterday equals the investment,
  and a portfolio without a chart is not recorded as a zero.
- **Ghostfolio's percentages are a return on the amount invested.** A change
  of -0.21 on a portfolio worth 654.87 read -0.07%, because 300 had been
  invested. The card shows Ghostfolio's figure as it comes.
- **Ghostfolio has no API keys.** The security token of an account is
  exchanged for a JWT that lasts 180 days; a wrong token gets 403, a wrong JWT
  401, and the admin endpoints answer 403 to an ordinary account.
- **Homebox's item list has no warranty field.** Items are entities in this
  version, and their summary leaves the warranty out; the CSV export has it
  for every item in one request, so the warranty card reads the export.
- **Homebox counts the total value two ways.** The statistics multiply by the
  quantity (four batteries at 5.00 counted 20.00); the totalPrice of the
  entity list covers only its page and ignores the quantity. The card takes
  the statistics.
- **Homebox 0.26.2 documents /v1/currency and answers 404.** The currency is
  on /v1/groups.
- **Komodo reports success before it has done anything.** A restart answered
  200 with success at once, also for a user without permission on the stack;
  only the finished update a moment later said it had failed. nexdeck follows
  the update to its end and shows what it says.
- **Five wrong Komodo keys lock the address they came from.** The sixth
  request got 429 for 15 seconds, and so did the right key from the same
  address. A key without permissions sees empty lists rather than a refusal,
  and with the agent of a server gone every stack on it reads unknown rather
  than down.
- **Without an API_TOKEN line in app.conf, NetAlertX's token changes at every
  start.** NetAlertX draws one when it starts and writes it nowhere, so a card
  set up with it stops working after the next restart. Saving the settings
  once keeps it.
- **A NetAlertX device that goes offline while it is new still says New.** Its
  devStatus stays New, and only devPresentLastScan 0 tells that it was missing
  in the last scan, so the cards read that field.
- **NetAlertX gives its times without a time zone.** devFirstConnection and
  devLastConnection are in NetAlertX's own TIMEZONE setting, which the cards
  ask /settings/TIMEZONE for.
- **A container that restarts on a Docker network comes back to NetAlertX as a
  new device.** It gets a new MAC address, and its old entry stays behind as
  offline.
- **A Netdata child that stops streaming takes its alerts with it.** Within
  seconds the parent marks it stale, its health reads disabled and its raised
  alerts leave the list, so the node card shows it as Stale without a load and
  the overview counts only the nodes that report.
- **Netdata's `/api/v1/alarms` only sees the node it is asked on.** On a
  parent that is the parent alone; the cards use `/api/v3/alerts`, which
  answers for every node streaming to it.
- **Ollama has no unload call of its own.** A generate request without a
  prompt and with `keep_alive: 0` unloads the model; it answers `done_reason:
  "unload"` with 200 even for a model that was not loaded, and 404 only for
  one Ollama does not know.
- **A model loaded in Ollama takes more memory than its file.** `/api/ps`
  reports the memory in use: a model of 258 MB on disk took 364 MB loaded with
  a context of 4096.
- **Ollama has no sign-in at all.** A made-up bearer token gets 200 like none,
  so its port belongs inside the network.
- **Every request with an Open WebUI key marks its owner as active.** A card
  polling with an administrator's key would keep that administrator active for
  good, so the key's own user is left out of the active count and its row
  shows no time.
- **Open WebUI gives a made-up key and a user's key on an administrator's
  address the same 401.** Only the detail text tells them apart. API keys are
  off by default, and while they are off a key gets 403.
- **Open WebUI merges models of the same id across connections.** An OpenAI-
  compatible connection to the same Ollama added nothing to the model list
  until it was given a prefix.
- **PhotoPrism answers a wrong password with an empty library.**
  `/api/v1/config` gives 200 in public mode with every count at 0, so the
  adapter insists on user mode and calls anything else a refused password.
- **A PhotoPrism client access token cannot list photos.** It reads the counts
  and may index, but every photo search answers 400 "Unable to do that"; an
  app password of an account works.
- **PhotoPrism answers the index call only when indexing is over.** A second
  start meanwhile gets 500 "Already running", and no REST answer tells that an
  index runs.
- **Failed sign-ins leave no trace in Pocket ID's audit log.** A wrong login
  code, one of the wrong length and one used twice all get 401, and the log
  gains nothing; version 2.14 has no event for a failed attempt, so the card
  shows sign-ins only.
- **No Pocket ID API key can make another one.** Creating a key with an API
  key gets 403 api_key_auth_not_allowed. Without a browser, a login code from
  `pocket-id one-time-access-token <user>` exchanged at `/api/one-time-access-
  token/<code>` gives the session that makes a key. STATIC_API_KEY is the
  other way, and it adds an administrator called Static API User to the user
  list, which the card leaves out.
- **A Pocket ID key of a user who is not an administrator sees neither the
  users nor the audit log.** Both answer 403, so the cards need an
  administrator's key.
- **Sportarr's `wanted` counts the coming events too.** `/api/stats` said 56
  where `/api/wanted/missing` listed 40: it counts every monitored event
  without a file, including those still to come, so the cards take the list's
  total instead.
- **A made-up Sportarr key gets the same 401 as none.** `/api/health` answers
  without any key and cannot tell a working key from a wrong one, so the
  connection test asks `/api/system/status`.
- **Tandoor's shopping list hands back what was already bought.** Entries
  ticked off within the user's recent days (at most 14) come back with
  checked: true, so the card leaves them out itself.
- **A Tandoor token with the scope read is refused when it ticks something
  off.** Reading works with read; ticking off answered 403 until the token had
  read write. A missing or made-up token gets 403 as well, not 401.
- **Starting Tube Archivist's downloads answers 200 even with nothing to
  download.** The task runs and does nothing, so the card offers the button
  only while something waits and no download runs.
- **A Bearer token counts as no token at Tube Archivist.** It wants
  `Authorization: Token`; `Bearer` gets the same 403 as none, a wrong token
  403 "Invalid token.".
- **An empty Tube Archivist queue counts as null, not 0.**
  `/api/stats/download/` hands out `null` for every count until something
  waits.
- **Wallos takes its API key only as a request parameter.** In an X-API-Key
  header it answered "Missing parameters". The card sends the key in the body
  of a POST, so it never stands in an address or an access log.
- **Wallos answers a wrong API key with HTTP 200.** A missing and a made-up
  key both came back as 200 with success false; only the body tells.
- **Without exchange rates Wallos adds other currencies as if they were the
  main one.** 15.49 USD went into the September total as 15.49 EUR, with a
  note about the missing Fixer key. The card then shows "Not converted" and
  keeps that sum out of its history.
- **Watchtower forgets its last run when it restarts.** The status answered
  204 without a body until the first run and again after every restart, and
  the history and the metrics started from zero. A check for updates does not
  count as a run.
- **Watchtower counts an image no registry has neither as failed nor as
  skipped.** Its digest lookup got 404, and the run still reported nothing
  failed.
- **What's Up Docker leaves a session cookie behind when an account signs
  in.** After one request with the administrator's user and password, the same
  client got in with no credentials, a made-up token and a wrong password, and
  a read-only token could start a check. nexdeck therefore takes only an API
  token, which sets no cookie.
- **What's Up Docker crashes when an update runs on a container that has
  none.** The trigger answered 500 "Cannot read properties of undefined", so
  the card offers the button only where WUD found an update and lists a Docker
  trigger for that container. An updated container comes back under a new id,
  and the old one is gone.
- **Zabbix answers a refused token with HTTP 200.** A missing or made-up token
  gets a JSON-RPC error "Not authorized." inside a 200, and `apiinfo.version`
  refuses any request that carries the token header.
- **Zabbix's `problem.get` includes suppressed problems unless told
  `suppressed: false`.** The problem view of Zabbix leaves them out.
  Suppressing takes effect a few seconds after the call, and an unsuppress
  sent in between is skipped without a word.
- **The plain Zabbix User role may acknowledge.** A user with read permission
  on a host group acknowledges its problems; closing one needs write
  permission, and an event the user may not see answers exactly like one that
  does not exist.

## 0.11.1 (2026-09-11)

### Fixed

- **Opening a wall display's link no longer locks you out of every other
  board.** The link leaves a kiosk cookie in the browser, and that cookie used
  to win over the signed-in account: every other board, its cards and its live
  updates answered "This kiosk token belongs to another board", and the app
  said only that the board could not be loaded. Now the account and the
  display each count for what they grant, and the higher of the two applies. A
  display without a sign-in still sees its own board and nothing else.
- **nexdeck no longer fills a Reolink device's sessions.** A Reolink hub lets
  only a few accounts in at once and keeps a session for an hour; after a few
  restarts it answered "too many users are signed in". Four ways of opening a
  session without closing it are gone: cards that started together each logged
  in on their own, the Test button and the dropdowns asked of the device never
  logged out, saving or deleting a connection dropped its session, and a
  renewed session kept the old one in place for its last minute.

## 0.11.0 (2026-09-11)

### New

- **A music player card for Plex, Jellyfin and Emby.** It plays the music
  library of the server in the browser: the newest albums, albums, artists,
  playlists, a search and the queue, with the cover filling the card and
  lending it its colour. Plays are not reported to the server, so nothing
  turns up in its history.
- **The music keeps playing from board to board.** When the card is out of
  sight, a floating bar takes over. Drag it into any corner or fold it into a
  round button with a progress ring, or put the player into the top bar
  instead. My settings > Music player.
- **Small cards open the library beside the board.** One button opens it as a
  sheet with the search inside. While nothing plays the card shows four covers
  or one, the newest albums or some picked at random; a cover opens its album,
  and the round button on it plays the album.
- **Playlists are edited on the server.** Make one from a track, an album or
  the whole queue, add and take out tracks, rename and delete. Smart playlists
  on Plex stay read-only.
- **Sound quality and volume per browser.** The original file, or converted to
  320 or 128 kbit/s. When a track stalls again and again, the player steps
  down by itself and says so. Jellyfin and Emby also make instant mixes. There
  is no volume slider on an iPhone or iPad, where the buttons on the side
  decide.
- **Who may play is who may act.** Somebody who may only look sees the card
  without buttons, and a kiosk plays only when its link allows actions.
- **0.9.0 and 0.10.0 were never published on their own.** Everything listed
  under them arrives with this release.

### Found while measuring

- **Plex lists a device for every client identifier it sees,** even when
  nothing is reported, and that entry cannot be deleted through its API.
  nexdeck always sends the same identifier.
- **Converted sound comes without a length and without Range,** from Jellyfin
  and from Plex alike. Skipping into such a track starts the conversion again
  at that second.
- **Plex refuses HLS for music** on every platform it was asked with. Jellyfin
  hands it out, and Safari gets converted sound from Jellyfin that way.
- **Jellyfin renames a playlist only through the item itself;** its playlist
  route answers 400 to an API key. Adding a track that is already in a
  playlist adds it a second time, so nexdeck leaves those out.
- **Emby runs untested.** It shares Jellyfin's API, and the server it was
  measured against held no music.

## 0.10.0 (2026-09-11)

### New

- **Five new integrations, each measured against a running instance before it
  was written.** All five start out of beta: every card was run against the
  service in throwaway containers, wg-easy with a real WireGuard client
  connected to it.
- **RomM:** every platform with its number of games and its size, the games
  added last, and a library summary.
- **NetBox:** the devices that are not active, failed ones first, how full
  each prefix is by the IP addresses documented in it, and an inventory of
  devices, sites and addresses.
- **Dawarich:** the kilometres of this month and this year, when the last
  point came in, and the distance of every month so far. The card warns when
  no point has arrived for a day, which is where a phone that stopped sending
  shows up.
- **wger:** your weight with the change over the last 30 days, and the latest
  weigh-ins with the change from the one before.
- **wg-easy:** which WireGuard clients are connected, with their traffic or
  when they were last seen, and how many are connected at all.

### Found while measuring

- **ArchiveBox was left out.** Its stable release 0.7.4 has no REST API; only
  the pre-releases do, and their number changes almost daily.
- **RomM answers a token it does not know with 500, not 401,** and its
  statistics need no token at all. A library scan cannot be started over the
  REST API.
- **NetBox answers the secret half of a v2 token with "Invalid v1 token".** A
  v2 token only works whole, starting with `nbt_`. A prefix carries no
  utilisation, so the card counts the addresses inside it.
- **Dawarich's distances lag behind its points.** After an import the points
  were counted at once and the distance stayed at 0 km; the job that
  calculates it runs every hour.
- **wger answers its API key sent as a bearer token with 500.** It has to be
  sent as `Token`.
- **wg-easy 15 dropped the addresses of version 14,** and only its client list
  carries the handshakes and the traffic.

## 0.9.0 (2026-09-11)

### New

- **Six new integrations, each measured against a running instance before it
  was written.** All six start out of beta: every card was run against the
  service in throwaway containers, and the tests carry the answers that came
  back.
- **Vikunja:** open tasks that are overdue, due today or due in the next days
  across every project, with the time they are due, and a summary of overdue,
  due today and open. What counts as today follows a time zone field on the
  integration.
- **Kimai:** the running timer first with the time it has run, then this
  week's entries, and a summary of the hours booked this week and today. A
  running timer can be stopped from the card.
- **Grocy:** products that expired, are overdue or due soon, and what fell
  below its minimum stock, with a pantry summary.
- **Shlink:** short URLs with their visits, most visited or newest first, and
  which of them no longer redirect because their validity ended or their
  visits are used up. The summary counts visits, bots and visits that led
  nowhere.
- **Meilisearch:** every index with its documents, an index whose last
  indexing failed first with the reason, and a summary with the documents and
  the size of the database.
- **Linkwarden:** the links saved last with their collection and tags, pinned
  ones only if wanted, and how many links, collections, pinned links and tags
  there are.

### Fixed

- **The buttons on the rows of the n8n and Synology cards work again.**
  Publishing a workflow, or starting and stopping a container or a virtual
  machine on a Synology, was refused with "This card is not offering any
  action right now." The check that a card only runs what it offered
  recognised a row's buttons in one of the two shapes adapters hand them over
  in. Found while pressing the new Kimai stop button in a browser.

### Found while measuring

- **Vikunja 2 has no `/tasks/all` any more.** An API token asking there is
  told its token is invalid, although it is fine. The list of tasks is
  `/tasks`. A token also cannot read the user's own time zone, which is why
  the integration asks for one.
- **Grocy lists an expired product twice,** as expired and as overdue. The
  list card shows it once.
- **Shlink keeps a short URL that no longer redirects in its list** without
  saying so, and counts the visit that met the 404 as an orphan visit instead.
- **Meilisearch answers a key that lacks a right exactly like a wrong key,**
  and its default read-only admin key can read every other key. The field asks
  for a key of its own. A failed task stays in the task list after the index
  has recovered, so the cards judge an index by its latest task.
- **Kimai reads the times of its filters in the user's own time zone** and
  refuses a time with an offset, so the card takes the zone and the first day
  of the week from the user.

## 0.8.0 (2026-09-11)

### New

- **Eight new integrations, each measured against a running instance before it
  was written.** Like the six of 0.7.0, all of them start out of beta: every
  card was run against the service in throwaway containers, and the tests
  carry the answers that came back.
- **Gitea and Forgejo:** open issues or pull requests across your
  repositories, the latest Actions jobs with the red ones marked, from one
  repository or the ones that changed last, and a summary with the number of
  repositories.
- **CrowdSec:** the addresses and ranges this installation blocks, with the
  scenario and the time left, read with a bouncer key that may read decisions
  and nothing else.
- **Semaphore UI:** how every template last ended, red ones first, and how
  many are running.
- **Karakeep:** the latest saved links and notes, and a reading list of what
  is not archived yet.
- **Mealie:** the meal plan from today on, what is still on the shopping list,
  and a kitchen summary.
- **Kopia:** every snapshot source with its last good snapshot, a failed one
  first with the reason.
- **Duplicati:** every backup job with its last good backup, a failed one
  first with the reason, and which job is running or waiting.

### Changed

- **"Failed" reads "Fehlgeschlagen" in German.** It said "Fehlversuche", which
  fit failed sign-ins but not a failed backup or job.

### Found while measuring

- **Kopia does not show a failed snapshot where the sources are listed.** The
  source stays idle with its older good snapshot; only the task list says it
  failed, and the call that started the snapshot answered with success. The
  task list is kept in memory, so a restart of the server forgets the failure.
- **Duplicati keeps an old error after a good run.** A job that failed and
  then ran fine still carries the error next to its new backup, so a job
  counts as failed only while its error is newer. The server's error flag
  stays on for the same reason until the notification is dismissed.
- **Gitea and Forgejo no longer agree on their list of workflow runs.** The
  field names, the states and even the order differ. The list of jobs answered
  the same on both, so the cards read that. Forgejo also names itself with the
  Gitea version it forked from, which the connection test leaves out.
- **CrowdSec answers no decision at all with `null`** instead of an empty
  list, and without a filter its list includes the whole community blocklist.
  The cards ask for this installation's own decisions unless told otherwise.
- **Mealie lists a meal plan in the order it was entered,** not by date.

## 0.7.0 (2026-09-11)

### New

- **Six new integrations, each measured against a running instance before it
  was written.** All six start out of beta: every card was run against the
  service itself in throwaway containers, and the tests carry the answers that
  came back, not the documentation's.
- **Cup:** which container images have a newer version waiting, the biggest
  step first, with a button that makes Cup look again. Cup checks only at
  start unless it has a refresh interval, so the summary says when it last
  looked once that is more than a day ago.
- **Healthchecks:** cron jobs and background work, down and late ones first,
  and a summary of how many are up, late and down. The hosted healthchecks.io
  works as well, and the read-only key is enough.
- **ChangeDetection.io:** watched pages with the latest change and the ones
  that fail, changes nobody has looked at yet, and a button that checks every
  watch now.
- **Miniflux:** the newest unread entries, the feeds that fail to fetch with
  the reason, and a summary of unread and failing.
- **autobrr:** recent releases with the filter and what the download client
  said, and a summary of pushed releases and the filters switched on.
- **Firefly III:** net worth, balance, spent and earned for the month or the
  year, which subscriptions are paid and which are due, and how full each
  budget is.

### Found while measuring

- **Healthchecks closes the connection after every answer without saying so.**
  Over a kept-alive connection, four of twenty requests sent back to back
  failed with "server disconnected". The adapter asks for the connection to be
  closed, and then none did.
- **ChangeDetection.io's watch list lacks what its documentation promises.**
  Neither `paused` nor `notification_muted` is in the list of 0.60.4, so a
  paused watch reads as not checked yet.
- **Firefly III answers a missing token with its sign-in page** unless the
  request asks for JSON, and a subscription made through its API counts as
  neither paid nor unpaid until it is switched on.
- **Cup exits at start when a single registry answers 429.** Nothing nexdeck
  can change; the card then says Cup cannot be reached.
- **autobrr's statistics count since its first start.** The summary does not
  stay red over an error from weeks ago; it warns only when no filter is
  switched on.

## 0.6.2 (2026-09-10)

### Changed

- **A phone shows the board in the order it was arranged.** The phone and the
  tablet each kept a layout of their own, written once when a card was added
  and never again, so arranging a board on a monitor left both as they were.
  Measured on a board of 25 cards: 6 stood in the same place on the phone as
  on the monitor, one was 15 places off, and 19 were half the width of the
  screen, lists included. There is now one arrangement. From 700 pixels up the
  board is drawn as arranged, only narrower or wider, so a wall tablet shows
  what was set up at the desk. Below that the cards are stacked in reading
  order, row by row and left to right, at the full width; two cards that are
  small on the wide board and equally tall share a row.
- **On a phone, edit mode leaves the order alone.** A card cannot be dragged
  or resized there any more, and a note says that cards are arranged on a
  wider screen. Settings and removing work as before, and the arrow keys still
  move a card in the wide arrangement.
- **Layouts saved for the tablet and the phone are no longer used.** They stay
  in the database and in exported files, so an older version reading the same
  data still finds them, and nothing saves them any more.

### Fixed

- **The demo board comes with its arrangement again.** Setting up with the
  demo placed every card three columns by two, in the order it was made,
  instead of the arrangement the demo describes. The demo appended each place
  to the very lists the database session keeps as the stored value, so the new
  value compared equal to the old one and was never written: in the database
  of a fresh setup, the Media page had eleven cards and not one saved
  position. Boards set up with the demo before keep the arrangement they show
  now.

## 0.6.1 (2026-09-10)

### Fixed

- **Nexview covers show again on the approval card.** nexdeck's service worker
  answered every request that was not for its own API by fetching it itself,
  pictures from other addresses included, and that fetch failed where the
  page's own image would have been allowed. Measured against the built image:
  the same poster loaded with the worker blocked and failed with it active.
  Nexview is the first adapter to hand the browser a picture from somewhere
  else, every other one goes through nexdeck's own image proxy, which is why
  it had not shown before. The worker now leaves anything from another address
  to the browser. A test in the built arrangement loads a picture from a
  second origin on a page the worker controls, and it failed before the fix.

## 0.6.0 (2026-09-10)

### New

- **Approve Nexview requests from the board.** A new Nexview card, **Requests
  to approve**, lists what is waiting with its cover and who asked for it, and
  approves or turns it down with one press. When a request still needs a
  target folder or a quality profile, pressing Approve opens a sheet with the
  folders and profiles of that request's own instance: a film in 4K goes to a
  different Radarr than the same film in 1080p, so one list for all of them
  would be wrong for three of the four. Where Nexview cannot say which folders
  there are, the row has no Approve button rather than a button with an empty
  list.
- **The card follows what the key may do, not the account's role.** It asks
  Nexview's `/api/v1/me` first. An administrator with a read-only key carries
  `role: admin` and still cannot approve anything, and a card built on the
  role builds a button that always fails. With a key that may only read, the
  requests are listed without buttons and the card says why; the connection
  test says it at setup as well.
- **A card can ask for a choice before an action runs.** An action used to
  carry either fixed values from the card or one free-text field. Approving
  needs two picks at once, from lists that differ from row to row. An action
  may now carry several blanks, and a blank may be a pick list the card hands
  over with its answer, so the guard checks the pressed value against exactly
  the list that was on screen, the same way it checks every fixed parameter. A
  list of several never starts on its first entry: "nobody chose" must not
  turn into a folder a title then lands in.
- **The wall display asks the same question as the board.** Both now share one
  confirmation sheet. They carried the same one twice, and a press on the wall
  on an action with blanks would have gone out half empty and come back
  refused.
- **The approval card's buttons show without a hover.** Most lists keep their
  row buttons hidden until the pointer is over the row, so a restart button on
  every container does not clutter the card. A wall display with a touchscreen
  has no pointer, and on a card whose rows exist to be pressed the buttons
  would never have been seen. A card now says whether its row buttons should
  always show.

### Changed

- **`Action.ask` is `Action.asks` now, a list.** One adapter used the single
  blank, MeTube, and it has been moved over.

## 0.5.2 (2026-09-10)

### Fixed

- **The board of a fresh installation comes alive after five seconds where it
  used to take fourteen, and the cause was one client too many.** Every
  service logo a card shows is fetched by the server and kept on disk, and on
  a new installation nothing is kept yet: the demo board asks for eleven of
  them at once. The proxy built a fresh HTTP client for each, and building one
  costs about a second, because it builds a TLS context and reads the
  certificate bundle. That second is not spent waiting for the network. It is
  spent on the event loop, so nothing else in the server moves while it
  passes, and eleven of them in a row cost 11.35 seconds. Recorded in a real
  browser: the loop stood still for 15.6 of 20 seconds, the live stream needed
  5.4 s before it was open, and the board answer that carries the first data
  of every card came back after 14.3 s. It comes back after 5.6 s now. What
  this looked like from a chair: a board full of cards that stayed empty, and
  a button card that led nowhere, because a card shows nothing until its first
  answer arrives and a button card carries where it leads in that answer.
- **A message no longer swallows the press meant for the button underneath
  it.** The message bubble sits in the bottom right corner for five seconds,
  and that is exactly where a settings sheet keeps its Save button. A press
  meant for Save landed on the message. On screen that is "I press Save and
  nothing happens", and the natural response is to press again, which does not
  help either. Nothing inside a message is there to be clicked except its own
  close button, so the bubble lets presses through now and the close button
  keeps its own.
- **A notification, a web push, a sign-in and the look for a newer version no
  longer stop the server for a second each.** The same client-per-call as
  above, in four quieter places. Somebody with a phone, a tablet and two
  browsers paid four seconds of a stopped server for one notification; the
  update check is the one an administrator presses by hand and then watches.
  All five places now keep one client for the life of the process, the way the
  reachability checks have since 07.09.2026, and a test counts the clients so
  it cannot come back.

## 0.5.1 (2026-09-09)

### Fixed

- **A setting made in a card no longer jumps back, and this time the cause was
  measured rather than guessed.** Two roads carry the same card into the
  browser: the stream pushes each answer as the server makes it, and every
  board request brings a snapshot of the whole board along. They arrive in
  whatever order the network feels like. Recorded in a real browser: saving a
  card sent the new answer over the stream 120 ms later, and a board request
  that had started 40 ms *before* the save answered 20 ms after that, carrying
  the state from before it. The older snapshot won. On a card the server reads
  every fifteen seconds nobody notices; on a clock, whose next fetch is an
  hour away, the old settings stay until the page is reloaded. An answer older
  than the one already on screen is now turned away, whichever road it came
  by.
- **A card's own answer cannot be overtaken by one already in flight.**
  Changing a widget's settings cancels its running fetch, but a cancel only
  takes effect at the next await, and between the adapter answering and the
  answer being published there is none. So a fetch made with the settings from
  before the save could still be put on the board. The collector now counts a
  widget's settings changes and throws away an answer that belongs to an older
  count.
- **A card whose settings changed at the wrong moment kept refreshing.** The
  check above answered the widget loop with "this widget is gone", which is
  how a deleted card stops its task, so the card would have sat unchanged
  until the next restart with nothing saying why. Found while testing the
  check itself.
- **A saved card keeps what was saved until the board really carries it.** It
  used to be released as soon as a board request came back, and a request
  already in flight comes back with what the server had before the save.

## 0.5.0 (2026-09-09)

### New

- **A card can bring its own history.** Every chart so far drew what nexdeck
  collected, which stops after 24 hours because that is how long the minute
  rows are kept. A card can now hand over a history of its own, with real
  timestamps, and have it drawn as a line or as bars. Speedtest Tracker is the
  first: **History**, over 24 hours, 7, 30 or 90 days, download, upload or
  both. The door this opens is the point: Prometheus, Proxmox's own statistics
  and Tautulli all keep more than a day.
- **A failed measurement is a gap.** The line breaks where a run failed
  instead of dipping to the floor, which would draw an outage that never
  happened. The scale starts at nought for the same reason: from the lowest
  reading, a three percent wobble looks like a cliff.
- **Proxmox VE, Speedtest Tracker and Immich leave beta**, all three confirmed
  against live instances.
- **MeTube, with a field you type an address into.** A card with a text field
  and a button: paste a video address, press, and MeTube fetches the file. Two
  more cards beside it, **Downloads** and **Download count**, with a button
  per row to remove an entry or try a failed one again. MeTube has no login of
  its own, so the connection asks for an address and nothing else.
- **A card may leave one blank for whoever is standing in front of it.** Every
  action in nexdeck is reachable only because the card put it in its last
  answer with exactly those parameters, and free text has no fixed value to
  compare. So the adapter declares the blank: which single parameter it is,
  and what may go in it. Everything else about the action still has to match
  what was offered, and the typed value is checked before any adapter sees it.
  An address gets the rule a member-supplied address gets everywhere else in
  nexdeck: http or https, a host, nothing that only answers to the server
  itself.
- **A row can hand its file to the browser.** MeTube fetches to the server,
  which is where the file then sits. A finished row now carries a save button
  beside its bin, and the bytes come through nexdeck rather than from a link
  to the service: across origins the browser ignores a download link and plays
  the video in a tab instead, and on a homelab where only nexdeck is published
  it could not reach the service at all. What may be asked for is the list the
  card last delivered, the same guard the actions have.

### Fixed

- **The bin button removed nothing and said it had.** MeTube keeps its lists
  under the address of a download, while the id it prints on the row is the
  video's own; asked to delete by that id it answers ok and does nothing. It
  got past the first round of tests because the fixtures carried no address at
  all, so the adapter fell back to the id and the wrong thing looked right.
- **A button said what it did in English.** Adapters answer in English, the
  way they write every label, and cards translate those by wording. The one
  sentence a button produces was the exception: "Removed." stood in English on
  a German board, in the one place the eye goes right after a press. A
  sentence the service itself wrote back stays as it came, which is right:
  that is MeTube speaking, not nexdeck.
- **A waiting row says so in our own words.** "Preparing" came straight from
  MeTube, and a word taken from a service is a word no translation file has.
- **The scan button was a grey box.** `refresh-cw`, the symbol on the "look
  for new files" button shipped in 0.4.0, was not in the set the frontend
  bundles, and the fallback for an unknown symbol is a grey square that looks
  like an icon which failed to load. A guard now walks every symbol an adapter
  puts on a button, not only the logo beside a card's title.
- **The history card pages, because the tracker ignores `per_page`.**
  Measured: 5 and 500 both answer with 25. Asking once would have shown the
  last 25 measurements and labelled them 90 days.
- **Which end of the list is the newest is asked, not assumed.** It is
  undocumented, and the tracker this was written against holds two results on
  one page, so it could not be measured. The card reads the first and the last
  page and compares the timestamps; walking the wrong way would draw the
  oldest measurements under the words "the last 7 days".

## 0.4.0 (2026-09-08)

### New

- **A card can be asked to draw itself differently.** Three drawings on top of
  the one an adapter picked: a list becomes **bars**, measured against its
  largest row; a card that knows what its slices are becomes a **ring**; and a
  card that records two numbers or more becomes a **chart** of both. The
  choice sits in the widget settings under View, next to the dial that was
  already there. 91 list cards, 63 cards with two metrics and 5 with slices
  offer one today, and no adapter had to be edited for the first two: the rule
  lives in `WidgetType`, the way the row tick boxes already did.
- **Plex's server load card can be a dial.** It carries four percentages, and
  a dial shows one, so the settings sheet asks which: Plex's CPU or memory, or
  the host's. The same three pieces the Synology system card has had since it
  learned the trick, plus a tick box per row, so the rows a dial does not show
  can be taken off the card instead of sitting under it unread.
- **Look for new files, from the card.** Plex, Jellyfin and Emby have a
  **Libraries** card: one row per library, and a button that asks the server
  to look for new files. On Plex the button sits on every row; on Jellyfin and
  Emby only on the card, because only reading everything works there. Jellyfin
  and Emby say in the same answer which library is being read and the card
  shows it, with a progress bar; Plex reports that nowhere but its activity
  list, so its rows stay quiet about it.
- **A button card can trigger an action.** The third thing it does, next to
  opening a board and opening an address: pick a connection, pick what it
  offers, pick what it acts on, all three from lists. A library is "section 7"
  on one server and an item id on the next, so nothing is typed, and a name
  written by hand would point at nothing the day it is renamed.
- **What a button may reach is declared by the adapter, not by the card.**
  Every other action in nexdeck is reachable only because the card that offers
  it put it in its last answer, which is the guard from 0.2.0; a button's
  answer comes from its own options, and those are written by whoever may edit
  the board. So adapters declare a short allowlist: three do, with one action
  between them. On a press the target is checked again against the list the
  service itself hands out, because a target that is not on it either never
  existed or is gone.
- **What works, measured against the three real servers.** Plex scans one
  section and says "Scanning Films" in its activity list two seconds later.
  Jellyfin and Emby answer 204 to `POST /Items/{id}/Refresh` on a library and
  then do nothing at all: the scan task does not run, `RefreshStatus` never
  moves, and `metadataRefreshMode=ValidationOnly` changes neither. Only `POST
  /Library/Refresh` runs there, and it reads everything. None of that is in
  the specification, which names all three calls without saying which has an
  effect. So the card offers per library only where per library works: a
  button labelled "Films" that quietly reads every library would be worse than
  no button.
- **The dangerous switches are never named.** `replaceAllMetadata` and
  `replaceAllImages` default to false on Jellyfin and Emby, and the call sends
  neither, so a scan looks for files and leaves what is there alone. Plex's
  `force=1` is its rewrite of the metadata and is not sent either. Two tests
  hold both, because the safe call and the destructive one are one query
  parameter apart.
- **The ring is declared, never guessed.** Only a fetch knows what its numbers
  are parts of, so only a fetch writes the slices. Pi-hole's card shows
  queries, blocked and clients, and blocked is already inside queries: adding
  the three would draw a whole that is nowhere in the world. A card that has
  not worked its slices out stays what it was.

### Fixed

- **A saved change jumped back to the old one.** Pick a look in a card's
  settings, save, and the card showed the new look for a moment and then the
  old one until the page was reloaded. `onSaved` sets a hold on the preview so
  the card keeps the new options until the server has fetched with them; a
  tick later the sheet refetches the widget, finds its draft options equal to
  the saved ones, and reports "nothing to preview any more", which cleared the
  hold. The card then fell back to the collector's last answer, which still
  had the old options. It had been that way for as long as the sheet has had a
  preview.
- **The connection picker on a button offered all twenty-eight connections**,
  though its own help text says "only connections that offer something a
  button may trigger" and twenty-five of them offer nothing. It names the
  three that declare an action now, built from the registry rather than
  written out, so it cannot go stale the day a fourth one does.
- **A demo connection said it had nothing to offer.** Its address is
  `demo.invalid`, so asking it for a list asked nothing, and the sheet drew
  the honest conclusion from an answer that was not one. Demo connections
  answer from their own invented data now, which is where the card's rows come
  from anyway.
- **Synology's virtual machines were measured against the wrong thing.** The
  memory of a guest was divided by what it was assigned instead of by the
  host's, so a healthy machine reported itself 102% full; a cap at 100 and a
  comment calling the overshoot "overhead" kept it looking deliberate. The
  processor load came out ten times too high on the list card and was left out
  of the single card entirely, on a docstring saying the API reports none.
  Both figures now match what the Virtual Machine Manager shows for the same
  guest, held against a live DSM.
- **The machine picker offered Docker containers.** Both Synology cards asked
  a field called `which` and got one merged list, so picking a container on
  the machine card answered "there is no machine called immich_postgres". Two
  questions, two lists; a card saved before the split keeps its choice.
- **A button's look waited for the server.** How a card is drawn is nothing a
  service knows, but `look` and `colour` came back from a fetch, so choosing
  "symbol only" changed nothing until the page was reloaded. The card reads
  its own options now, which is also what makes the choice visible while it is
  being made.
- **Proxmox answered with no node and looked healthy.** With Privilege
  Separation on, a token inherits nothing from its user, and `/nodes` is then
  HTTP 200 with an empty list: the summary read "0 / 0 guests, 0 nodes". It
  says what happened now, and names the permissions. The single-guest card no
  longer asks for the node list it never used.
- **A fresh Speedtest Tracker failed its connection test.** It asked
  `results/latest`, which an installation that has not measured yet does not
  have, and blamed the address for a 404. It asks the list and reads the
  status code, so an empty tracker tests green.
- **UniFi's switch card had no demo of its own.** It fell through to the
  console summary, so in demo mode a switch showed the network's numbers and
  an empty port list. Nothing threw, so nothing said so, and the demo board is
  where the screenshots on the project page come from.
- **The chart drew one line of however many it had.** It took the first metric
  and threw the rest away. UniFi's console measures WAN in and WAN out, the
  server has stored both since the day it was written, and the card drew one;
  putting two cards side by side to compare them gave each its own scale, so
  the comparison was wrong as well as awkward. Every line is drawn now, on one
  scale, with a legend that names them the way the card does.

### The test bench

- **79 tests for the drawings, the library scan and the action button**, each
  held against a mutation: twenty-eight mutations, twenty-eight caught, judged
  on the return code rather than on the word "failed" in the output. Six are
  about refusing to draw (bars of rows that carry "2.5 s", a ring whose slices
  are all nought); five are about refusing to destroy (a library id carrying a
  path, Plex's `force=1`, Jellyfin's `replaceAllMetadata`, an action no
  adapter declared, a target the service does not know). One mutation was
  itself broken and passed for the wrong reason: `[] or [x]` is `[x]`, so it
  changed nothing. It was written again.
- **A guard against a demo that answers with another card's data.** A `demo`
  is a chain of `if widget_kind == ...` with a fall-through at the end, so a
  kind added to `widgets` and forgotten in `demo` does not fail: it quietly
  returns whatever the last branch makes. The guard compares the shape of
  every demo against the others of the same adapter, and ignores two cards
  drawn by the same renderer, because two poster walls carry the same fields
  on purpose. It found UniFi's switch on its first run.
- **The loose-key guard learned what a widget kind is.** It reads any `'a.b'`
  string whose first part names a section of `en.json`, and `kind:
  'plex.load'` is shaped exactly like one. The value of a `kind:` property is
  skipped now, and only that: a section-wide exception would have blinded it
  to every loose `plex.*` string there is. The skip has a floor of its own, so
  it cannot quietly become dead code, and the guard was measured against a
  real loose key afterwards.

## 0.3.0 (2026-09-08)

Four new cards, a place to look after the files you upload, and n8n.

### New

- **Button card.** One card, one button, and nothing typed by hand: it opens a
  board, a page of one, or an address, picked from a list rather than spelled
  out in a syntax. Three looks (symbol and name, symbol alone at twice the
  size, name alone) and a colour if you want one. The name on that colour is
  black or white by luminance rather than by guess, because on half the
  colours somebody might pick the other choice cannot be read.
- **Picture card.** One picture, or a list of them as a slideshow with an
  interval, a crop and captions. Upload a file or name an address; both go in
  the same list, and a picture already on the server can be taken out of the
  media rather than uploaded again.
- **The clock has a face with hands**, drawn as one SVG with no library, and a
  colour for the digits or the hands. The hands are read out of the formatted
  time rather than off the Date: a clock set to another zone would otherwise
  draw one time and print another underneath it.
- **One container, one guest.** Pick a single container or virtual machine and
  see everything the service reports about it. Docker, Portainer, Synology's
  Container Manager and its Virtual Machine Manager, and Proxmox all answer.
  Docker's network counters, block IO and process count come along, which the
  container lists have been throwing away since the start.
- **n8n.** Workflows with their state and a button to publish or take one
  back, the most recent runs with how long each took, and a summary with the
  failure rate of the window it read.
- **Media.** My settings > Media lists every file you have uploaded with its
  size, its date and what still shows it. Deleting one names the cards and
  boards that would show a placeholder afterwards, and the server refuses the
  delete without that word rather than trusting the screen to have asked.
  Uploading the same file twice is one file now.
- **Icons of your own.** The icon picker takes an upload, keeps them above the
  two collections, and can delete one again.
- **Boards are sorted by a handle**, the way a list on a phone is, rather than
  by two arrow buttons. The same handle answers the arrow keys, so the list
  can still be sorted without a mouse.

### Fixed

- **A dragged row lost its drag.** Sorting the board list moved one place and
  then went dead, downwards. Not a direction: reordering moves the handle's
  own node in the DOM, and a moved node loses the pointer capture, so from the
  second step on the events went to whatever sat under the cursor.
- **Looking for an update needed the daily check to be on.** The button was
  hidden behind the switch, and the address behind it refused while the switch
  was off, so the one person most likely to want to look now and then, the
  administrator who deliberately keeps a daily outbound call off, was the only
  one who could not. The switch still decides whether nexdeck asks by itself;
  the button asks once, because somebody pressed it. Opening the About page
  with the switch off still reaches nobody, and there is a test holding that
  now.
- **The DSM password stopped travelling in the address.** Synology's login
  sent it in the query part, where it lands in DSM's own access log and in the
  log of every reverse proxy in between. It goes in the body now, measured
  against DSM 7.4.1.
- **A card drawn as a dial is measured as one.** Two cards showing the same
  dial had different floors under them, and nothing on screen said why.
- **The Synology volume card offers its volumes in the dial view.** It filters
  its rows twice, and the list the settings sheet builds its boxes from was
  written down after the first pass, so in the dial view the sheet said the
  card had nothing to pick from.
- **Tautulli leaves beta**, confirmed against a live instance.

### The test bench

- **Two guards on the numbers in the README**: the badge at the top has to
  count the services that exist, and every service has to stand in the adapter
  document. That badge said 79 when there were 78 once already, and in a
  browser that is invisible.
- **The end-to-end test presses a button card**, drags a board row both ways
  and past the end of the list, and checks what a card does while the board is
  being arranged. All of it in a real browser, because jsdom has no layout and
  every one of those tests passes there whatever the code does.

## 0.2.0 (2026-09-07)

A deep read of the whole codebase, and then the repairs it found: 146 points,
worked through in fourteen blocks. Nine of them were holes somebody could have
walked through. Every fix was held against a mutation, and the ones that could
be measured against real hardware were.

### Security

- **A board named after a number reached another board.** A board's slug may
  be digits, and the lookup tried the slug before the number, so whoever
  called their board "7" was told they owned board 7: they could read the live
  data of every private board there, run its actions, move its cards onto
  their own and delete them.
- **An action on a card could be anything.** The server took the action name
  and its parameters as given, so a member with the "act" level on one board
  could send a container name that was never on any card and stop it. An
  action must now have stood in the card's last delivered data, with exactly
  those parameters.
- **The board import read the server's environment.** `${VAR}` is meant for
  the operator's own files under `data/boards/`. The same code served the
  import that every member may call, so a member could import a board whose
  connection carried `${NEXDECK_SECRET_KEY}` and read it straight back out of
  the connection list. An import over HTTP now expands nothing and creates no
  connections.
- **The machine's own metadata service was in reach.** A widget option is
  enough to name an address, and `169.254.169.254` hands out the credentials
  of the host. Every outbound client is now built by one factory with one rule
  about where not to go, and the rule hangs on the client, not on the call.
- **Uploads could run in nexdeck's own origin.** An SVG walked past a check
  that named three strings. Every uploaded file is now served with a sandbox
  of its own, and the policy covers the addresses under `/api/` as well: the
  icon proxy hands out SVG it fetched from a public collection, and that is a
  document that can run script.
- **Secrets stayed out of the log, the export and the archive** in the places
  they were still getting through.
- **The second factor counts on every way in.** The OIDC return path opened a
  session past a configured factor; a downgraded guest could still edit; an
  empty `sub` counted as an identity.
- **Password guessing was capped per address, and the address is not ours.**
  Behind a reverse proxy the client address is whatever a header says.
  Attempts are now counted per account as well.
- **The DSM password stopped travelling in the address.** Synology's login
  sent it in the query part, where it lands in DSM's own access log and in the
  log of every proxy in between. It goes in the body now. Measured against DSM
  7.4.1.

### New

- **A way back in when the last administrator is locked out.**
  `NEXDECK_RESCUE=1` prints a one-time sign-in link, good for fifteen minutes,
  and does not start the server. To the terminal only, never to the log: a
  sign-in link in a log file is a sign-in link in every backup of that log
  file.
- **Running nexdeck, written down.** [docs/operating.md](docs/operating.md)
  covers the data volume, why the key file and the database belong together,
  backups, restoring, updating and the Docker socket. Seventeen settings that
  were documented nowhere are in the README, and a guard keeps that table in
  step with the code.
- **A board can be arranged without a mouse.** Arrow keys move the focused
  card, Shift resizes it, all three form factors follow, and the same save
  path runs as after a drag. Until now a board could be arranged with a mouse
  and by no other means.
- **While editing, the whole card is the handle.** A card whose face is a link
  or a strip of bars had nothing to take hold of but the padding at its rim.
- **A card is measured as what it is drawn as.** A card switched to a dial was
  still held to the floor of the view it declares, so two cards showing the
  same dial had different minimum sizes.
- **Old records are cleaned up on a schedule**, uploads nobody references are
  swept, and every limit has a number behind it that can be set.

### Fixed

- **A card could fall silent for good.** An unreadable secret, an adapter this
  build no longer has, or any unexpected failure ended the widget's refresh
  task, and the dead task was still held, so the error was never even printed:
  a blank card and an empty log.
- **A card that does not know a number says so.** Missing values were drawn as
  zero, which reads as "measured and fine". A card with nothing to divide by
  now says it does not know, and 54 places that computed a percentage got the
  same rule.
- **A board never belongs to nobody.** Deleting a user left their boards
  ownerless; the delete now asks what should become of them and either hands
  them over or removes them.
- **An import reads before it deletes.** Replacing a board used to throw the
  pages away and then look at the file.
- **A connection's number no longer haunts the cards that named it.** SQLite
  hands out deleted row numbers again, so a new connection inherited the cards
  of the old one.
- **A stale board layout is refused rather than silently overwritten** when
  two browsers arrange the same board.
- **A `/api/` address that does not exist answers JSON**, not the whole
  dashboard page with HTTP 200.
- **The interface can be read without guessing.** Six colour tokens were below
  the contrast the text on them needs, in both the dark and the light mode;
  dialogs held the focus for the first time; the phone reaches a board's
  pages, and the edit bar fits on it.

### Faster

- **The response cache forgets again**, has a ceiling, and three adapters
  stopped writing keys that could never be hit. A board with a Plex history
  card grew by a few hundred megabytes a day.
- **Home Assistant costs one query, not one per event.**
- **A board's sparklines are a sparkline again**: the history call handed out
  every point of twenty-four hours, of which the browser keeps eight percent.
- **A widget tick no longer repaints the whole board.**
- **Less goes over the wire**: answers are compressed, the service worker no
  longer precaches 1.45 MB of alphabets and a video library nobody has asked
  for yet.

### The test bench

- **Playwright measures the built frontend behind FastAPI**, which is what the
  image ships. The dev server sets no Content-Security-Policy, so everything
  the real policy blocks passes in front of it and fails behind it, silently.
- **Coverage is measured** on the run that happens anyway: 82.1% backend,
  33.1% frontend, both with a floor that CI holds.
- **Three guards had no floor** and would have passed on an empty scan. One of
  them was looking for a pattern that no longer existed.

## 0.1.0 (2026-09-06)

### New

- **Live boards.** The server collects every service once and pushes changes
  to every open browser over Server-Sent Events. Sparklines from 24 hours of
  condensed history.
- **79 integrations.** Docker, Proxmox, Proxmox Backup Server, Portainer,
  Coolify, Synology DSM, Unraid, TrueNAS, Nextcloud, Syncthing, Pi-hole,
  AdGuard Home, Technitium, NextDNS, UniFi, MikroTik, FRITZ!Box, Traefik,
  Nginx Proxy Manager, OPNsense, pfSense, Tailscale, Headscale, Gluetun,
  authentik, Speedtest Tracker, Scrutiny, UPS through PeaNUT, Reolink, Plex,
  Jellyfin, Emby, Tautulli, Immich, Nexview, Seerr, Overseerr, Jellyseerr,
  Radarr, Sonarr, Lidarr, Readarr, Prowlarr, Bazarr, SABnzbd, NZBGet,
  qBittorrent, Transmission, Deluge, Home Assistant, Uptime Kuma, Beszel,
  Glances, Prometheus, Grafana, Gotify, ntfy, Audiobookshelf, Navidrome,
  Komga, Kavita, Calibre-Web, Tdarr, Unmanic, FileFlows, Maintainerr,
  Jellystat, Paperless-ngx, evcc, Frigate, Hacker News, YouTube, GitHub
  releases, share prices, Twitch, Wake-on-LAN. Plus clock, weather, RSS, JSON
  API, iCal, calendar, notes, bookmarks, iframe and app tiles.
- **Actions on the cards.** Restart containers, start VMs, pause downloads,
  approve requests, toggle Home Assistant entities. Destructive actions ask
  once; every action is logged.
- **Three screens.** Desktop, phone as an installable app with a bottom bar,
  and wall displays through kiosk links with page cycling and night dimming.
- **Users and sharing.** Administrators, users and guests; boards shared per
  user or per role with view, edit or act.
- **Reachability checks** for app tiles with uptime bars and outage
  notifications after a threshold.
- **Notifications** through Telegram, e-mail, Web Push, ntfy, Gotify, Discord,
  Slack and Apprise.
- **Boards as files.** Export and import as YAML; files in `data/boards/`
  provision boards; Docker labels `nexdeck.*` and `homepage.*` create tiles.
- **OpenID Connect** sign-in next to local accounts, personal API tokens,
  English and German interface.
- **Live preview while editing.** Widget settings and the board look show
  every change on the card before it is saved; closing the sheet discards it.
- **Free placement.** Cards stay where they are dropped, gaps allowed; a board
  option pushes them up instead.
- **Plex for operators.** Findings (updates, remote access, scans, load),
  server load with history, users and their devices, and the most watched
  titles of the week or month.
- **App tiles follow an integration.** Pick a connected service in a tile's
  settings: name and icon come as suggestions, the link and the reachability
  check take the service's address on every view. Change the address once, in
  the integration, and every tile follows.
- **Confirmed against live instances.** Plex, Jellyfin, Emby, Radarr, Sonarr,
  Lidarr, SABnzbd, Seerr, Synology DSM, UniFi Network, Reolink, Home
  Assistant, Nexview, Nginx Proxy Manager, authentik and ntfy have had every
  widget run against a real service and lost the beta mark; the other adapters
  keep it until someone confirms them.
- **Reolink cameras.** A Home Hub, an NVR or a single camera: the camera list
  with battery and what each one detects right now, findings (offline, low
  battery, storage), and one camera large as a self-renewing snapshot or as
  live video. The server relays the camera's HTTP-FLV stream with the session
  token and the browser plays it with Media Source Extensions; no transcoder,
  no extra service, no password in any address. H.264 streams only; a browser
  without Media Source Extensions falls back to snapshots. Confirmed at a Home
  Hub with seven cameras. Reolink devices allow only a few sessions, so
  nexdeck holds one per integration, logs out when it stops, and waits a
  minute after the device has refused a login for want of sessions.
- **Jellyfin and Emby for operators.** Findings (pending restart, failed or
  running tasks, scans, failed sign-ins, errors in the activity log, low disk
  space), users with their devices and the most played titles, read from the
  activity log; recently added as a poster grid, one tile per series. Neither
  API reports the server's own CPU or memory, so there is no load card for
  them.
- **Recently added with covers.** Plex shows the newest movies, series or
  albums as a poster grid; posters and stream thumbnails come through the
  server, so no service token ever appears in an image address.
- **Sign in with Plex.** The Plex integration gets its token from plex.tv
  through a PIN and offers the account's own server, local address first; no
  token to copy out of an XML page.
- **UniFi with an API key.** Network 9.0 consoles are read through the
  Integration API with a key from the console; no local account and no two-
  factor exception needed. Older controllers keep the account sign-in.
- **Fourteen more services, the ten that were missed most.** Bazarr closes the
  *arr chain; Overseerr and Jellyseerr stand under their own names next to
  Seerr; Immich counts pictures and the room they take; Traefik and Nginx
  Proxy Manager finally cover the reverse proxy, with the days a certificate
  has left; the UPS arrives through PeaNUT; OPNsense and pfSense answer for
  everyone who does not run Ubiquiti; Nextcloud reports users, files and free
  space; Scrutiny reads the state of the single disk, which is the only number
  that announces a failure before it happens; Tautulli brings the Plex numbers
  people already have; and Gotify and ntfy, which nexdeck could only write to,
  are now readable as well. Every one of them comes with demo data and its
  widgets, and every parser is proven against a recorded answer.
- **The media corner, eleven more.** Audiobookshelf and Navidrome for what is
  listened to, Komga, Kavita and Calibre-Web for what is read, Tdarr, Unmanic
  and FileFlows for what is converted in the background, Maintainerr for what
  the clean-up rules have collected, Jellystat for the numbers beside
  Jellyfin, and Frigate, the standard answer to video surveillance. Calibre-
  Web has no API and is read through the address of its own table view, which
  the card says out loud when a version moves it.
- **Network and access, seven more.** Tailscale and Headscale for the tunnel
  that is always up, Gluetun for the one a downloader hides behind, Technitium
  and NextDNS beside Pi-hole and AdGuard, MikroTik for everyone who does not
  run Ubiquiti, and authentik, which nexdeck could already sign people in with
  and can now be read the other way. Skipped for want of a documented API: WG-
  Easy, OpenWrt, Omada and Authelia.
- **The rest of the house, seven more.** Grafana says which alert rules are
  firing, Coolify what is deployed and what is building, Syncthing whether the
  folders are in sync, Proxmox Backup Server how full the datastores are and
  whether the jobs ran, Paperless-ngx what came into the inbox, the FRITZ!Box
  what the line is doing, and evcc where the power in the house goes. Skipped:
  Dockge, which speaks only over its socket, Komodo, whose state values the
  documentation does not spell out, and the ESPHome dashboard, whose REST
  endpoints are marked deprecated and undocumented in their own repository.
- **Content feeds, a corner of their own.** Hacker News, YouTube, GitHub
  releases, share prices and Twitch, under a new heading in the widget
  library. Only Twitch needs credentials, and those are an application at
  dev.twitch.tv rather than an account; everything else reads what those
  services hand out to anyone. Each one ships a ready-made set of sources, so
  a card says something before anything is typed, and an own list replaces it.
- **Wake-on-LAN.** One card, one button, one MAC address: the magic packet
  that wakes a machine, and, if it was given an address, whether the machine
  is answering yet. The broadcast only travels inside the network the
  container sits in, and the field says so, because that is what everyone gets
  wrong.
- **The bar reaches outside.** Ctrl+K still finds boards, cards and settings,
  and now hands a typed word on: to a search engine, or to a service that is
  already connected. A shortcut jumps straight there, so `!y cats` goes to
  YouTube. The targets are set once under Settings > System > Search, and the
  connected services can be taken over with one press.
- **A colour and a style sheet of your own.** Seven accent colours, or any
  colour typed in, applied to every account and both brightnesses. Underneath,
  a style sheet the operator writes, loaded on every page after everything
  nexdeck ships. It is checked before it is stored: @import would fetch a file
  from somewhere else, and a closed style tag would be a hole.

### Fixed

- **A board named after a number reached another board.** A board's slug may
  be digits, and the code that looks up the board a page or a widget belongs
  to tried the slug before the number. A user who called their board "7" was
  therefore asked about board 7 whenever the server checked who may touch a
  widget of it, and was told they owned it: they could read the live data of
  every private board, run its actions, move its cards onto their own board
  and delete them. The lookup by number is now its own path that never touches
  a slug, and a new board can no longer be called after a number.
- **The board import read the server's environment.** `${VAR}` in a
  connection's settings is meant for the operator's own files under
  `data/boards/`. The same code served `POST /api/v1/boards/import`, which
  every member may call, so a member could import a board whose connection
  carried `${NEXDECK_SECRET_KEY}` and read the value straight back out of the
  connection list. That key signs every session and unlocks every stored
  secret. An import over HTTP now expands nothing, creates no connections at
  all, and refuses a connection an administrator reserved.
- **An uploaded SVG could run as part of nexdeck.** The check named three
  strings, and `onbegin=`, `onmouseover=` and `onload =` with a space walked
  past all three. Uploads are served from nexdeck's own address, so a hit
  would have run with the session. The check is wider now, and every uploaded
  file is served with a sandbox of its own, so a miss is no longer a hole.
  Every answer the server sends, including the ones under `/api/`, now says
  not to guess its type.
- **Password guessing was capped per address, and the address is not ours.**
  Behind a reverse proxy the client address is whatever a header says, so a
  guesser sent a new one with each attempt. Attempts are now counted per
  account as well, which nobody can spoof, and signing in successfully no
  longer clears the counter of the address it came from.
- **The machine's own metadata service is out of reach.** A widget option is
  enough to name an address, and `169.254.169.254` hands out the credentials
  of the host. Everything else on the network stays reachable, because that is
  what the product is for.
- **A card could fall silent for good.** An unreadable secret or an adapter
  this build no longer has ended the widget's task, and because the dead task
  was still held its error was never even printed: a blank card and an empty
  log. Those two now put a readable message on the card and try again later.
  One connection whose secret cannot be read no longer stops every
  reachability check in the installation either.
- **Five open advisories in Starlette.** Among them one that poisons
  `request.url.path` and walks past path-based checks. FastAPI 0.121 capped
  Starlette below the fixed version, so both were lifted. Every pinned
  dependency, 51 Python and 615 npm packages, now has nothing open against it,
  and `backend/tools/audit_deps.py` checks that in one run.

### Faster

- **The response cache forgets again.** Nothing ever removed an entry, and
  three adapters put the current second into the address they asked for, so
  every fetch wrote a key that would never be looked up. A board with a Plex
  history card grew by a few hundred megabytes a day. Entries now expire out
  of the cache, the cache has a ceiling, and those three questions are rounded
  to their own cache window so the cache can actually hit.
- **Home Assistant costs one query, not one per event.** The listener's
  docstring promised "at most once per second each" and there was no throttle
  at all: every state change opened a database session on the event loop and
  loaded every widget of the integration. A house with a few hundred entities
  does that dozens of times a second. The map from entity to card is now read
  once, and a card is refreshed at most once a second whatever the house does.
- **The log follower writes in batches and stops when nobody looks.** One
  transaction per line, on the event loop, for as long as the container talks.
  And the function that stops a follower existed from the start with nobody
  calling it, so a log card opened once kept its stream until the server
  restarted.
- **A board's sparklines are a sparkline again.** The history call handed out
  every point of twenty-four hours for every metric, about a megabyte and a
  half on a full board, of which the browser keeps eight percent. It is
  thinned to what a sparkline can draw, and the call no longer fires one extra
  query per card to ask whether it has a check.
- **A widget tick no longer repaints the whole board.** The board and the
  kiosk page subscribed to the entire live store, so any update anywhere re-
  rendered every card, once or twice a second, forever on a wall display. Both
  now subscribe only to the parts they use, and the grid's three layouts are
  no longer rebuilt on every tick.
- **Two icons that answered 404 on every single board load.** The bookmarks
  card shipped with `book` and `activity`, which are drawn symbols and not
  logos any collection has. A drawn symbol is now drawn instead of fetched,
  whether or not it carries the prefix.
- **New cards are named in the language they were added in.** Picking
  "Fehlende Untertitel" in the library used to produce a card titled "Missing
  subtitles": the title is stored text, and only the English word reached the
  server. The service keeps its own name, and the rule against a doubled word
  still reads the English pair, so "UniFi Network" does not become "UniFi
  Network Netzwerk".
- **Profile pictures.** Every account can upload one under My settings >
  Profile; it stands in the bar, in the account menu and in the list of users.
  PNG, JPEG, GIF or WebP up to 2 MB, checked by its first bytes and never by
  its name. A new picture replaces the old file, deleting the account deletes
  it, and only signed-in browsers may fetch one.
- **The same bar on every page.** Unread notices, dark and light as two
  segments, the language, and the account behind its picture: one set of
  tools, in the board bar and on every other page. Dark and light say which of
  the two is on instead of showing what a click would do, and the language can
  be switched without going into the settings.
- **A mail server for the installation.** System > Mail server holds one SMTP
  server that nexdeck itself uses, with a test message that goes out before
  anyone depends on it. Notification channels keep their own servers; this one
  is for what has to leave the house before a sign-in, a forgotten password
  first of all. The password is stored encrypted and never travels back to the
  browser.
- **An address in every profile.** My settings > Profile takes an e-mail
  address, unique across accounts, so a password reset can end at exactly one
  of them. Nothing else is sent to it.
- **Administrators set passwords.** A password button on every account in
  System > Users, no old password needed; every session of that account ends
  with it. The way back in when someone has locked himself out.
- **Notifications rebuilt.** One row of services with their logos, the ways
  you have set up as tiles below, and the one you are working on opened
  underneath with a step-by-step guide beside the fields. A service can hold
  as many ways as you like. Saving and sending a test are one button, because
  a test says nothing about fields nobody kept. Channel fields and event names
  are translated by their English wording like the adapters, and a guard keeps
  a new one from slipping through in English.
- **Boards can be deleted** where they are listed, with a confirmation that
  names how many cards go with them. Every board opens to show its pages with
  the number of cards on each, and a page can be deleted there; a board keeps
  its last page.
- **Everyone's list holds their own boards.** An administrator may open every
  board in the house, which used to mean his list and his menu filled up with
  everybody else's. Now he sees what belongs to him and what was shared with
  him, and a switch above the list shows all of them when he actually wants
  that.
- **A tick decides what stands in the menu.** Boards without it keep their
  place in the list and their address; the menu at the top holds the ones
  worth switching to. The board being looked at is always in it, so it can
  still say where you are.
- **Connections can be locked for users.** A tick in the connection's
  settings, and only administrators build cards on it. Users neither see it in
  their list nor pick it in the library; what the administrator has already
  built with it keeps running on every board he shared.
- **The board list says whose board it is.** An administrator holds every
  board at the owner level, so the list used to label a colleague's board as
  his own. Now the owner's name stands next to the name, and the badge says
  "Administrator" where that is the reason he may act.
- **A guest with no board can still get out.** The "no board yet" screen had
  no bar and therefore no account menu: whoever landed there could not even
  sign out. It sits in the frame now, and it says what a guest is waiting for.
- **An About page.** What this installation is (version, boards, cards,
  connections), where the project lives (source, releases, issues, website,
  licence), the update check with a "check now" beside the answer it produced,
  and the thanks: the dashboards that came first, the icon collections, Open-
  Meteo, the notification services, and every library nexdeck stands on with
  its licence. Names and logos of the services belong to their projects, and
  the page says so.
- **Own settings apart from the system.** What belongs to a person (profile,
  boards, notification channels, API tokens) lives under My settings; what
  belongs to the installation (integrations, users, instance) lives under
  System, reached from the account menu. The connections stay readable for
  every signed-in account, because they answer the first question when a card
  turns red; changing them stays with the administrator, and the list of users
  is his alone. Old addresses under `/settings` still lead to the right page.
