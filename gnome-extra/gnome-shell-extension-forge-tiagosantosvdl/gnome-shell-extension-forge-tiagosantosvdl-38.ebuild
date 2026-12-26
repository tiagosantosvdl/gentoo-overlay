# Copyright 2026 Tiago Santos
# Distributed under the terms of the GNU General Public License v2

# Written by scripts/update.py

EAPI=8

MY_UUID="forge@tiagosantosvdl.github.io"

DESCRIPTION="Tiling window manager for GNOME Shell (modified version of Forge)"
HOMEPAGE="https://github.com/tiagosantosvdl/gnome-shell-extension-forge"
SRC_URI="https://github.com/tiagosantosvdl/gnome-shell-extension-forge/releases/download/v${PV}/${PN}_${PV}.zip"
S="${WORKDIR}"

LICENSE="GPL-3 GPL-3+ MIT CC-BY-SA-4.0"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

RDEPEND="
	>=gnome-base/gnome-shell-45
	<gnome-base/gnome-shell-52_alpha
"
BDEPEND="app-arch/unzip"

src_install() {
	insinto "/usr/share/gnome-shell/extensions/${MY_UUID}"
	doins -r .
}

pkg_postinst() {
	if [[ -n ${REPLACING_VERSIONS} ]]; then
		elog "Log out and back in to load the new version."
	else
		elog "This version uses the settings of the original extension."
		elog "Log out and back in, then disable the original and enable this one:"
		elog "  gnome-extensions disable forge@jmmaranan.com"
		elog "  gnome-extensions enable ${MY_UUID}"
	fi
}
