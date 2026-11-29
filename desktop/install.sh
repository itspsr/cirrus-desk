#!/bin/sh
set -eu

cd "$(dirname "$0")"

install -Dm644 dawn-over-cirrus.jpg /usr/share/backgrounds/cirrus/dawn-over-cirrus.jpg
install -Dm644 cirrus-desk.png /usr/share/icons/hicolor/96x96/apps/cirrus-desk.png
install -Dm644 panel.xml /etc/xdg/xfce4/panel/default.xml
install -Dm644 xfdesktop.xml /etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml
install -Dm644 xfwm4.xml /etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml
install -m644 launchers/*.desktop /usr/share/applications/

# Retain the desktop environment's other system defaults.
sed -i \
  -e 's/name="ThemeName" type="string" value="Xfce"/name="ThemeName" type="string" value="Arc-Dark"/' \
  -e 's/name="IconThemeName" type="string" value="Tango"/name="IconThemeName" type="string" value="Papirus-Dark"/' \
  -e 's/name="FontName" type="string" value="Sans 10"/name="FontName" type="string" value="Inter 10"/' \
  -e 's/name="DecorationLayout" type="string" value="menu:minimize,maximize,close"/name="DecorationLayout" type="string" value="close,minimize,maximize:menu"/' \
  /etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml
