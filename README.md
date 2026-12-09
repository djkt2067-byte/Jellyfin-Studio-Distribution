# Jellyfin Studio distribution

Jellyfin Studio is an unofficial administrator plugin for Jellyfin. The v0.1.1 package targets Jellyfin Server 12.1.0.

## Install from the catalog

Sign in as a Jellyfin administrator and open **Dashboard → Plugins → Manage Repositories**. Add the stable manifest URL and install **Jellyfin Studio** from the catalog. Restart Jellyfin during your maintenance window, then open **Dashboard → Plugins → Installed → Jellyfin Studio → Settings**.

- Stable feed `https://raw.githubusercontent.com/djkt2067-byte/Jellyfin-Studio-Distribution/main/manifests/stable.json`
- Experimental feed `https://raw.githubusercontent.com/djkt2067-byte/Jellyfin-Studio-Distribution/main/manifests/experimental.json`

The experimental feed starts empty. Enable one Studio feed per server. If both are enabled, Jellyfin can choose the highest compatible version across them.

## Manual installation

Download the stable ZIP and its SHA-256 sidecar from the release. On Windows, use `Get-FileHash -Algorithm SHA256` on the ZIP and compare the result with the sidecar. Stop Jellyfin during your maintenance window and extract the ZIP directly into a new `Jellyfin Studio_0.1.1.0` folder under the server's active plugins directory. Start Jellyfin and open Studio settings.

Studio stores its configuration separately from versioned plugin folders. A v0.1.0 manual installation can install v0.1.1 once through the stable catalog to opt in to subsequent native updates. Jellyfin applies each staged update after its next restart.

On a Windows computer where `localhost:8096` opens a different media server, use the address of the Jellyfin instance. If Jellyfin is the IPv4 server on port 8096, open [Jellyfin Web on IPv4](http://127.0.0.1:8096/web/index.html#/dashboard/plugins).

## Source and licensing

Jellyfin Studio v0.1.1 is distributed under GPL-3.0-only. The plugin ZIP includes the GPL license and a corresponding-source notice. The separate source snapshot contains the files and instructions needed to build this release. [v0.1.1 corresponding source](https://github.com/djkt2067-byte/Jellyfin-Studio-Source/releases/download/v0.1.1/Jellyfin-Studio-0.1.1-source.zip)
