# Mint app installer

Personal Linux Mint workstation provisioning, separated from the dotfile repo.
This is a relocation and small maintenance pass on the existing scripts, not a
new installer framework. Run scripts as your normal user; they invoke sudo as
needed. **Read a script before running it.** `make check` does not provision.

## Scripts

| Script | Purpose |
|---|---|
| `install-mint-apps` | Existing broad personal bootstrap: APT repositories/packages, tmux plugin manager, fzf, tldr, pinned fd, Python venv, SSH key and glow |
| `installmintdeps` | Focused build dependencies and optional dwm session utilities; moved from configure-sl and deduplicated |
| `install-debian-nerd-fonts` | Install DroidSansMono and JetBrainsMono Nerd Fonts globally; also supports Debian/Ubuntu |
| `install-brave-flatpak` | Install Brave from Flathub system-wide; requires Flatpak already installed |
| `reset-cinnamon-settings` | Deliberate reset of this user's Cinnamon interface/WM/theme settings; **not called by any installer** |

Each script supports `--help` without making changes. The two Mint package
scripts reject other distros. The font and Flatpak helpers remain independently
usable; none requires configure-sl or the other application repositories.

## Focused dwm setup

The layout is:

```
~/.local/src/
  mint-app-installer/  # Mint packages and optional personal provisioning
  void-app-installer/  # Void packages/services, independently maintained
  configure-sl/       # shared dwm launch mechanics, resources examples
  dmenu/ dwm/ dwmblocks/ st-reflow/  # independently built applications
```

For a Mint desktop that already works, use the focused script rather than
rerunning all personal provisioning:

```sh
cd ~/.local/src/mint-app-installer
./installmintdeps
./install-debian-nerd-fonts   # optional if using other installed fonts
```

Build/install applications from their own checkouts; no aggregate installer is
required. Then, in `../configure-sl`:

```sh
make check
sudo make install-launcher  # launcher/private helpers only
make install-user-config    # WITHOUT sudo; creates only missing user defaults
# Review fonts and DPI in ~/.config/X11/machine.resources (example uses 11 pt/144 DPI).
# Back up any existing dwm.desktop outside xsessions before explicitly registering:
sudo make install-lightdm-session
```

Keep stock LightDM/Cinnamon entries and the default session. Do not restart
LightDM with unsaved work. Log out normally and select dwm. Console startup and
rollback are documented in configure-sl. No script here registers a LightDM
session, enables/restarts a display manager, or rewrites ~/.xinitrc.

`~/.Xresources` may remain a symlink into your dotfile repository for shared
colors/preferences. `~/.config/X11/machine.resources` is local to each machine.
configure-sl loads shared resources first, then local ones. Its opt-in user
config target preserves existing files and symlinks; it does not manage dotrepo.

## Full personal provisioning

```sh
./install-mint-apps
```

Existing choices are retained: WezTerm and Charm/glow APT repositories, a source
fzf install, Cargo tealdeer, fd-musl 10.3.0 when the installed fd is older, TPM, Python
venv, and SSH key setup. It is interactive and **not a general idempotent repair
tool**: it removes/replaces fzf at `~/.local/bin/fzf`, removes distro tldr/tealdeer,
removes any pipx tldr installation, and changes external package sources.
A current Rust toolchain (install via https://rustup.rs), curl, GnuPG, sudo and
working networking must be available before running. Tealdeer is built with
`cargo install tealdeer --locked` into `~/.local/share/tealdeer`, linked at
`~/.local/bin/tldr`, and its cache updated using that explicit path. Keep
`~/.local/bin` on PATH. This avoids the obsolete cache URL in Mint's APT version. The pinned fd download currently
supports amd64; other architectures fail that step rather than install a wrong
binary. Third-party downloads have not been exercised by the headless tests.

The script calls its sibling `installmintdeps` by absolute script-relative path,
so the caller's working directory does not matter. It optionally installs the
launcher from `DWM_SESSION_DIR` (default `~/.local/src/configure-sl`) if present.
It never clones that repo, builds the four applications, creates user defaults,
or registers a LightDM session. Missing session integration is reported/skipped.

Font options: `FONT_ROOT` defaults to `/usr/local/share/fonts/NerdFonts`;
`NERD_FONTS_RELEASE` defaults to `latest` or can be a tag such as `v3.4.0`.
Existing marked font installations are skipped: this is a bootstrap helper, not
an automatic font updater. To change a pinned release, review/remove the old
family marker/destination deliberately before rerunning.

## Migration and maintenance

Moved here (no old-path forwarding scripts):

- `~/.config/scripts/install-mint-apps`
- `~/.config/scripts/install-debian-nerd-fonts`
- `~/.config/scripts/install-brave-flatpak`
- `~/.config/scripts/reset-cinnamon-settings`
- `~/.local/src/configure-sl/installmintdeps`

On this machine `~/.config/scripts` points into
`~/.config/dotrepo/store/config/scripts`; those moves therefore appear as deletions
in dotrepo. Review/commit those deletions separately so a later dotrepo restore
does not resurrect obsolete installers. The new repository starts without a
remote or commits; configure/publish it separately if desired. Existing history
remains available in dotrepo/configure-sl.

Other distro installers, utilities, package inventories and downloaded .deb
files remain where they were. The OpenMandriva script's historical comment about
being a port of install-mint-apps is not a runtime dependency.

Small make-work fixes accompany the move: valid shebangs/help, explicit Flathub
selection, correct pinned Nerd Font URLs, no duplicate session package list,
script-relative dependency invocation, temporary fd downloads and both fd/fdfind
command names, correct Python venv detection, and preservation of existing SSH
private keys/TPM directories. Broad provisioning choices otherwise remain intact.

## Tests only

```sh
make check
```

Tests use isolated PATH/HOME and fake privileged/network commands. They exercise
help/argument handling, the focused package list, fd handling and path wiring;
they do not install packages, download fonts or reset desktop settings. Also run
`make check` in configure-sl for staged launcher and user-config tests.
