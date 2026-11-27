# @file orca.nix
# @brief 打包 Orca IDE 官方 DEB 的桌面端和命令行工具
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{
  lib,
  fetchurl,
  runCommand,
  dpkg,
  buildFHSEnv,
  appimageTools,
  makeWrapper,
  release,
}:
let
  inherit (release) version;
  desktop = fetchurl release.desktop;
  runtime = buildFHSEnv (
    appimageTools.defaultFhsEnvArgs
    // {
      name = "orca-ide-runtime";
      runScript = "env";
      targetPkgs =
        p:
        appimageTools.defaultFhsEnvArgs.targetPkgs p
        ++ [
          p.stdenv.cc.cc.lib
          p.git
          p.gh
          p.libnotify
          (p.python3.withPackages (ps: [ ps.pygobject3 ]))
          p.xclip
          p.xdotool
          p.xorg-server
        ];
    }
  );
in
runCommand "orca-ide-${version}"
  {
    inherit version;
    pname = "orca-ide";
    nativeBuildInputs = [
      dpkg
      makeWrapper
    ];
    meta = {
      description = "Desktop workspace for parallel agentic development";
      homepage = "https://github.com/stablyai/orca";
      license = lib.licenses.mit;
      mainProgram = "orca-ide-desktop";
      platforms = [ "x86_64-linux" ];
      sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
    };
  }
  ''
    dpkg-deb -x ${desktop} unpacked
    mkdir -p "$out/libexec" "$out/bin"
    mv unpacked/opt/Orca "$out/libexec/orca"
    mv unpacked/usr/share "$out/share"
    test -x "$out/libexec/orca/orca-ide"
    test -x "$out/libexec/orca/resources/bin/orca-ide"

    makeWrapper ${lib.getExe runtime} "$out/bin/orca-ide-desktop" \
      --unset ELECTRON_RUN_AS_NODE \
      --add-flags "$out/libexec/orca/orca-ide"
    makeWrapper ${lib.getExe runtime} "$out/bin/orca-ide" \
      --add-flags "$out/libexec/orca/resources/bin/orca-ide"
    substituteInPlace "$out/share/applications/orca-ide.desktop" \
      --replace-fail 'Exec=/opt/Orca/orca-ide' "Exec=$out/bin/orca-ide-desktop" \
      --replace-quiet 'x-scheme-handler/orca;x-scheme-handler/orca;' 'x-scheme-handler/orca;'
  ''
