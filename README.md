<img src="https://github.com/djkt2067-byte/Jellyfin-Studio-Distribution/releases/download/v0.1.1/studio.png" alt="Jellyfin Studio" width="100">

# Jellyfin Studio

An unofficial Jellyfin plugin for planning premieres, checking television collections and managing Studio modules from one dashboard.

[All downloads](HISTORY.md) · [GPLv3 source](https://github.com/djkt2067-byte/Jellyfin-Studio-Source) · [Report an issue](../../issues)

## Choose your channel

| Channel | Studio | Jellyfin Server | What to expect |
|---|---|---|---|
| [Stable](https://github.com/djkt2067-byte/Jellyfin-Studio-Distribution/releases/tag/v0.1.1) | v0.1.1 | 12.1.0 | Administration, diagnostics, safe mode and settings recovery |
| Experimental archive | exp.4–9 | 12.1.0 | Earlier premiere and inventory tools |
| [Experimental](https://github.com/djkt2067-byte/Jellyfin-Studio-Distribution/releases/tag/v0.2.0-exp.15) | exp.10–15 | 12.4.0 | Premieres, release calendar and library completion |

Check the exact server version before installing. The stable build targets 12.1.0. No stable 12.4.0 build is listed. Experimental builds may change how schedules and recovery records are stored.

## Install

1. Back up server and Studio data. Test an experimental build on an isolated server first.
2. In **Dashboard → Plugins → Manage Repositories**, add **one** feed. Enabling both can select an unintended version.
3. Open **Catalog**, select **Jellyfin Studio** and check the version and target before installing.
4. Fully exit Jellyfin during a maintenance window. Start it again and verify the version under **Installed → Jellyfin Studio → Settings**.

**Stable feed**

```text
https://raw.githubusercontent.com/djkt2067-byte/Jellyfin-Studio-Distribution/main/manifests/stable.json
```

**Experimental feed**

```text
https://raw.githubusercontent.com/djkt2067-byte/Jellyfin-Studio-Distribution/main/manifests/experimental.json
```

For a manual download, compare the ZIP with its adjacent SHA-256 file before extraction. The catalog checksum is the MD5 used by Jellyfin. Never merge two plugin folders.

## Inside the experimental build

- Schedule releases or make announcements without media. View upcoming dates and verify publication.
- Inspect missing episodes and unverified inventories separately. Keep custom numbering for online series.
- Preview destination paths and review conflicts before moving a staged copy into a library.

## Upgrade and recovery

Pause automatic publication and let active transfers and playback finish. Back up plugin folders, settings, artwork, schedules, operations records, recovery files and protected originals. Record the active version and test the backup.

**Windows** can keep DLLs loaded after a dashboard restart. Fully stop the server process before replacing files. For exp.14 onward, follow `docs/Windows-Updates.md` in the [matching source archive](HISTORY.md). Keep prior versions outside the plugin scan path. Confirm one active version, schedules, protected files and normal playback before resuming publication.

To roll back, keep publication paused, stop the process and archive the failed version. Restore the prior verified package and matching configuration. Reconcile newer operations before restarting. Do not restore an older ledger over newer releases. Rolling back cannot recreate staging copies cleaned after publication.

## Known limitations

- Keep private staging outside all scanned libraries. Scanner exclusions alone cannot guarantee privacy.
- StudioLock is experimental and off by default. It provides neither encryption nor file permissions. Keep the recovery tool, locked originals and ledger, especially before returning to exp.11.
- Existing web sessions may need to reopen after playback. Viewer integration depends on the client build.

## Roadmap and support

Current priorities are reliable updates, safe recovery and premiere scheduling. Availability controls remain under investigation. Design and notification tools are longer-term proposals without release dates.

[Report a problem](https://github.com/djkt2067-byte/Jellyfin-Studio-Distribution/issues) with Studio, Jellyfin, operating system and client versions. Describe how to reproduce it. Remove tokens, server addresses, personal paths, media names and account information. Never post unredacted logs or database files.
