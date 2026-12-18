# Antigravity menubar patch for Cutefish

Restore **File** and **Help** in the Cutefish global menu when Antigravity IDE shows **Edit**, **View**, and the other menus but skips those two.

This unofficial Linux patch targets the native menu in Antigravity IDE. It was tested against **Antigravity IDE 2.10.0** on **Cutefish 1.0**. It leaves your desktop settings and editor preferences alone.

## Quick start

Use a writable, per-user installation of Antigravity IDE with the native menu already enabled. You need Git to clone the project and Python 3.8 or later at `/usr/bin/python3` to run it. There are no third-party Python dependencies.

1. Quit Antigravity IDE completely.
2. Open a terminal and run the following commands as your normal user.

   ```sh
   git clone https://github.com/DebpratimSharma/antigravity-menubar-patch-cutefish.git
   cd antigravity-menubar-patch-cutefish
   ./patch --check
   ```

3. If the check reports a compatible build, run `./patch`.
4. Reopen Antigravity IDE and focus an editor window. Look for **File** before **Edit** and **Help** after **Terminal**.

The default installation directory is `~/.local/opt/antigravity`. For another location, pass the folder containing `resources/app` to each command, for example `./patch --check --install-dir "$HOME/Apps/Antigravity"`. Do not use `sudo`.

## Update or undo

Quit the IDE before making changes. Run these commands from the project folder, then reopen the IDE.

| Command | Effect |
| --- | --- |
| `./patch --check` | Check compatibility or verify the existing patch and backup without writing anything. |
| `./patch` | Save an original copy and apply the menu fix. |
| `./update` | After installing an IDE update, check the new build and reapply the fix if needed. |
| `./unpatch` | Restore the original file for the currently patched build. |

Running a command twice is safe. To update the scripts themselves, run `git pull --ff-only`. The scripts run locally and never download IDE updates.

## Why the menus disappear

In the affected build, the Linux paths for File and Help in `shouldDrawMenu()` fall through to a check reserved for Google's internal Workspace menu. The patch moves that Workspace case ahead of File and Help. Both menus then reach the standard visibility check, while Workspace keeps its original restriction.

The only IDE file changed is `resources/app/out/main.js`. The patch checks for a single matching function and the expected case order before rewriting the file. If a newer build uses unfamiliar logic, the script stops. Check whether the new version already shows File and Help before reporting a compatibility issue.

## Backups and recovery

Keep the backups in `${XDG_STATE_HOME:-$HOME/.local/state}/antigravity-menu-patch/` until you have restored the original file. Each compressed backup is keyed by the SHA-256 hash of its patched file. Before restoring, the tool reapplies the change in memory and verifies that the result matches the installed file byte for byte.

If the backup is missing or damaged, or another tool has modified the patched file, restoration stops. Reinstall the official IDE build to recover its original files. Never copy a different build's `main.js` over your installation.

## Contributing

Run the tests on Linux as a regular user from the repository root.

```sh
python3 -m unittest discover -s tests -v
```

The tests use a temporary home directory and a synthetic menu fixture. To [report a problem](https://github.com/DebpratimSharma/antigravity-menubar-patch-cutefish/issues), include your IDE version, desktop environment, and the output of `./patch --check` with personal paths removed. Keep IDE bundles and backup files private.

## License

[MIT](LICENSE) © 2026 Debpratim Sharma. This repository contains the patch utility and its tests. Antigravity IDE is distributed separately. This project is independent of Google and Cutefish.
