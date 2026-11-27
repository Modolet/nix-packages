# @file clash-verge-rev.nix
# @brief 打包 Clash Verge Rev 官方 Linux DEB
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{
  lib,
  stdenv,
  fetchurl,
  dpkg,
  autoPatchelfHook,
  wrapGAppsHook3,
  libayatana-appindicator,
  libsoup_3,
  openssl,
  webkitgtk_4_1,
  gtk3,
  release,
}:
stdenv.mkDerivation {
  pname = "clash-verge-rev";
  inherit (release) version;
  src = fetchurl release.desktop;

  nativeBuildInputs = [
    autoPatchelfHook
    dpkg
    wrapGAppsHook3
  ];
  buildInputs = [
    libayatana-appindicator
    libsoup_3
    openssl
    webkitgtk_4_1
    gtk3
  ];
  runtimeDependencies = [ libayatana-appindicator ];

  dontUnpack = true;
  installPhase = ''
    runHook preInstall
    dpkg-deb -x "$src" unpacked
    mkdir -p "$out"
    cp -r unpacked/usr/. "$out/"
    mv "$out/share/applications/Clash Verge.desktop" "$out/share/applications/clash-verge.desktop"
    test -x "$out/bin/clash-verge"
    test -x "$out/bin/clash-verge-service"
    test -x "$out/bin/verge-mihomo"
    runHook postInstall
  '';

  meta = {
    description = "Mihomo desktop client";
    homepage = "https://github.com/clash-verge-rev/clash-verge-rev";
    license = lib.licenses.gpl3Only;
    mainProgram = "clash-verge";
    platforms = [ "x86_64-linux" ];
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
}
