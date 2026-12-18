# Orca plugins

This catalog lists my [Plane for Orca fork](https://github.com/ykorovko/orca-plane/pull/2). It pins the exact commit and file hash for each plugin.

## Install Plane for Orca

```sh
orca plugin catalog add ykorovko/orca-plugins
orca plugin install ykorovko.plane
```

Orca asks you to review the catalog and plugin separately. Follow the approval command it prints for each step.

If you use the [original plugin](https://github.com/decadance-dance/orca-plane), disable it before enabling this fork to avoid duplicate shortcuts and hooks. Orca treats the fork as a separate plugin with its own Plane connection.

Open a Plane ticket, click **Start work** and choose a Git repository. The panel remembers it for other tickets in the same Plane project. You can click **Cancel** to save the choice without launching an agent.

## Add a plugin

Keep original plugins in `plugins/<name>/`, each with its own `orca-plugin.json`. Forks stay in their own repositories so they can pull changes from upstream.

Run `orca plugin release-entry <plugin-directory> --json` on a committed revision. Add the entry to [orca-catalog.json](orca-catalog.json), copy the listing images into this repository and check their paths. Run `orca plugin validate orca-catalog.json --json` before pushing.
