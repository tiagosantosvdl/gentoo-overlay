# Gentoo overlay

Ebuilds for my modified versions of eight GNOME Shell extensions.

| Package in `gnome-extra/` | Modified version of | GNOME |
|---|---|---|
| [gnome-shell-extension-arcmenu-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-arcmenu) | ArcMenu | 45–51 |
| [gnome-shell-extension-brightness-restore-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-brightness-restore) | Brightness Restore | 45–50 |
| [gnome-shell-extension-caffeine-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-caffeine) | Caffeine | 45–51 |
| [gnome-shell-extension-dash-to-panel-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-dash-to-panel) | Dash to Panel | 46–51 |
| [gnome-shell-extension-forge-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-forge) | Forge | 45–51 |
| [gnome-shell-extension-freon-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-freon) | Freon | 45–51 |
| [gnome-shell-extension-notification-configurator-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-notification-configurator) | Notification Configurator | 46–51 |
| [gnome-shell-extension-topbar-weather-tiagosantosvdl](https://github.com/tiagosantosvdl/gnome-shell-extension-topbar-weather) | Topbar Weather | 46–51 |

The overlay has the latest release of each. It takes no issues or contributions.

## Installation

Add the overlay, as root:

```sh
emerge --ask --noreplace app-eselect/eselect-repository dev-vcs/git
eselect repository add tiagosantosvdl git https://github.com/tiagosantosvdl/gentoo-overlay.git
emaint sync --repo tiagosantosvdl
```

The packages have testing keywords (`~amd64` and `~arm64`). On a stable system, accept them:

```sh
mkdir -p /etc/portage/package.accept_keywords
echo '*/*::tiagosantosvdl' > /etc/portage/package.accept_keywords/tiagosantosvdl
```

Then install an extension, for example Freon:

```sh
emerge --ask gnome-extra/gnome-shell-extension-freon-tiagosantosvdl
```

These versions use the settings of the original extensions, so disable an original before you enable its modified
version. Portage shows the commands after the installation.

## License

The ebuilds and scripts are under the [GPL, version 2](LICENSE). Each extension has its own license, named in its ebuild.
