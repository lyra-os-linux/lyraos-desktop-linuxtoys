Name:           linuxtoys
Version:        7.2026.1224.0
Release:        0
%global debug_package %{nil}
Summary:        Graphical collection of tools for Linux
License:        GPL-3.0-only
URL:            https://linux.toys/
Source0:        linuxtoys-%{version}.tar.xz
Source1:        linuxtoys-update-self
Patch0:         linuxtoys-disable-self-update.patch
BuildRequires:  desktop-file-utils
BuildRequires:  hicolor-icon-theme
BuildRequires:  python3
Requires:       AppStream
Requires:       typelib-1_0-AppStream-1.0
Requires:       bash
Requires:       curl
Requires:       git
Requires:       gtk3
Requires:       python3
Requires:       python3-gobject
Requires:       python3-requests
Requires:       python3dist(urllib3)
Requires:       python3-certifi
Requires:       sudo
Requires:       typelib-1_0-Vte-2.91
Requires:       wget
Requires:       xdg-utils
Requires:       zenity
ExclusiveArch:  x86_64

# GTK/GObject resolves VTE through its typelib.
# The upstream release bundles two architecture-specific Python/Rust libraries.

%description
LinuxToys presents a curated collection of Linux tools and configuration
helpers through a graphical interface. This package disables LinuxToys'
upstream self-installer so application updates remain managed by RPM and the
signed Lyra repositories.

%prep
%autosetup -p1

%build
# The upstream release tarball contains an already assembled, interpreted
# application tree. There is no compilation step.

%install
mkdir -p %{buildroot}%{_prefix}
cp -a usr/. %{buildroot}%{_prefix}/
install -D -m 0755 %{SOURCE1} \
    %{buildroot}%{_datadir}/linuxtoys/helpers/update_self.sh
# Normalize executable interpreters so RPM detects the real runtime dependency.
find %{buildroot}%{_datadir}/linuxtoys -type f -name '*.sh' \
    -exec sed -i '1s|^#!/usr/bin/env bash$|#!/bin/bash|' {} +
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' \
    %{buildroot}%{_datadir}/linuxtoys/linuxtoys.py
# The upstream archive marks several import-only Python modules non-executable
# despite their python or python3 shebangs. Drop those shebangs to satisfy
# rpmlint.
find %{buildroot}%{_datadir}/linuxtoys -type f -name '*.py' ! -perm /111 \
    -exec sed -i '1{/^#!.*python/d;}' {} +
# Keep bundled ELF extensions in libdir; leave symlinks at their upstream
# import paths so Python and the GUI loader continue to find them.
install -d %{buildroot}%{_libdir}/linuxtoys
for library in _catalog_rs.abi3.so liblinuxtoys_gui.so; do
    mv %{buildroot}%{_datadir}/linuxtoys/app/$library \
        %{buildroot}%{_libdir}/linuxtoys/$library
    ln -s ../../../lib64/linuxtoys/$library \
        %{buildroot}%{_datadir}/linuxtoys/app/$library
done
find %{buildroot} -type d -name __pycache__ -prune -exec rm -rf {} +
find %{buildroot} -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
# On Lyra, LinuxToys opens only RPM files (and its own linuxtoys:// links):
# .deb, Flatpak, Snap, AppImage, Arch and Solus packages keep their default
# handlers. The shared MIME definitions only add the Arch and Solus types.
desktop-file-edit --set-key=MimeType --set-value='x-scheme-handler/linuxtoys;application/x-rpm;' \
    %{buildroot}%{_datadir}/applications/toys.linux.LinuxToys.desktop
sed -i '/<mediatype>/{/application\/x-rpm</!d}' \
    %{buildroot}%{_datadir}/metainfo/toys.linux.LinuxToys.metainfo.xml
rm -r %{buildroot}%{_datadir}/mime
desktop-file-validate %{buildroot}%{_datadir}/applications/toys.linux.LinuxToys.desktop

%check
grep -qxF 'MimeType=x-scheme-handler/linuxtoys;application/x-rpm;' \
    %{buildroot}%{_datadir}/applications/toys.linux.LinuxToys.desktop
test "$(grep -c '<mediatype>' %{buildroot}%{_datadir}/metainfo/toys.linux.LinuxToys.metainfo.xml)" = 1
grep -qF '<mediatype>application/x-rpm</mediatype>' \
    %{buildroot}%{_datadir}/metainfo/toys.linux.LinuxToys.metainfo.xml
if grep -R --exclude='*.so' -E 'https://linux\.toys/install\.sh|git[[:space:]]+pull' \
    %{buildroot}%{_bindir}/linuxtoys %{buildroot}%{_datadir}/linuxtoys; then
    echo 'upstream self-update bypasses RPM ownership' >&2
    exit 1
fi
test -x %{buildroot}%{_bindir}/linuxtoys
test -f %{buildroot}%{_datadir}/applications/toys.linux.LinuxToys.desktop
grep -qxF '__version__ = "%{version}"' \
    %{buildroot}%{_datadir}/linuxtoys/app/updater/__init__.py
bash -n %{buildroot}%{_bindir}/linuxtoys
bash -n %{buildroot}%{_datadir}/linuxtoys/helpers/update_self.sh
python3 -m compileall -q usr/share/linuxtoys

%files
%license %{_datadir}/linuxtoys/LICENSE
%{_bindir}/linuxtoys
%{_datadir}/applications/toys.linux.LinuxToys.desktop
%{_datadir}/icons/hicolor/*/apps/*
%{_datadir}/metainfo/toys.linux.LinuxToys.metainfo.xml
%dir %{_libdir}/linuxtoys
%{_libdir}/linuxtoys/*.so
%exclude %{_datadir}/linuxtoys/LICENSE
%{_datadir}/linuxtoys/

%changelog
