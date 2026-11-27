# @file siyuan.nix
# @brief 打包思源笔记官方 Linux DEB
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{
  lib,
  runCommand,
  fetchurl,
  dpkg,
  buildFHSEnv,
  appimageTools,
  makeWrapper,
  release,
}:
let
  desktop = fetchurl release.desktop;
  inherit (release) version;
  runtime = buildFHSEnv (
    appimageTools.defaultFhsEnvArgs
    // {
      name = "siyuan-runtime";
      runScript = "env";
      targetPkgs =
        p:
        appimageTools.defaultFhsEnvArgs.targetPkgs p
        ++ [
          p.stdenv.cc.cc.lib
          p.libnotify
        ];
    }
  );
in
runCommand "siyuan-${version}"
  {
    inherit version;
    pname = "siyuan";
    nativeBuildInputs = [
      dpkg
      makeWrapper
    ];
    meta = {
      description = "Local-first personal knowledge management";
      homepage = "https://github.com/siyuan-note/siyuan";
      license = lib.licenses.agpl3Only;
      mainProgram = "siyuan";
      platforms = [ "x86_64-linux" ];
      sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
    };
  }
  ''
    dpkg-deb -x ${desktop} unpacked
    mkdir -p "$out/libexec" "$out/bin"
    mv unpacked/opt/SiYuan "$out/libexec/siyuan"
    mv unpacked/usr/share "$out/share"
    test -x "$out/libexec/siyuan/siyuan"
    makeWrapper ${lib.getExe runtime} "$out/bin/siyuan" \
      --unset ELECTRON_RUN_AS_NODE \
      --add-flags "$out/libexec/siyuan/siyuan"
    substituteInPlace "$out/share/applications/org.b3log.siyuan.desktop" \
      --replace-fail 'Exec=/opt/SiYuan/siyuan' "Exec=$out/bin/siyuan"
  ''
