# Copyright 2026 Tiago Santos
# Distributed under the terms of the GNU General Public License v2

# Written by scripts/update.py

EAPI=8

MY_UUID="topbar-weather@tiagosantosvdl.github.io"

DESCRIPTION="Show the weather next to the clock (modified version of Topbar Weather)"
HOMEPAGE="https://github.com/tiagosantosvdl/gnome-shell-extension-topbar-weather"
SRC_URI="https://github.com/tiagosantosvdl/gnome-shell-extension-topbar-weather/releases/download/v${PV}/${PN}_${PV}.zip"
S="${WORKDIR}"

LICENSE="GPL-3+"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

RDEPEND="
	>=gnome-base/gnome-shell-46
	<gnome-base/gnome-shell-52_alpha
	dev-libs/libgweather:4[introspection]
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
		elog "  gnome-extensions disable topbar-weather@datamares.netlify.app"
		elog "  gnome-extensions enable ${MY_UUID}"
	fi
}
