# @file t3code.nix
# @brief 打包 T3 Code 官方桌面端和命令行发行版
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
  codex,
  release,
}:
let
  inherit (release) version;
  desktop = fetchurl release.desktop;
  cli = fetchurl release.cli;
  runtime = buildFHSEnv (
    appimageTools.defaultFhsEnvArgs
    // {
      name = "t3code-runtime";
      runScript = "env";
      targetPkgs =
        p:
        appimageTools.defaultFhsEnvArgs.targetPkgs p
        ++ [
          p.stdenv.cc.cc.lib
          p.git
          p.gh
          codex
        ];
    }
  );
in
runCommand "t3code-${version}"
  {
    inherit version;
    pname = "t3code";
    nativeBuildInputs = [
      dpkg
      makeWrapper
    ];
    meta = {
      description = "T3 Code desktop and command-line coding agent workbench";
      homepage = "https://t3.codes";
      license = lib.licenses.mit;
      mainProgram = "t3code-desktop";
      platforms = [ "x86_64-linux" ];
      sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
    };
  }
  ''
    dpkg-deb -x ${desktop} unpacked
    mkdir -p "$out/libexec" "$out/bin"
    mv "unpacked/opt/T3 Code (Beta)" "$out/libexec/desktop"
    mv unpacked/usr/share "$out/share"
    mkdir "$out/libexec/cli"
    tar -xzf ${cli} -C "$out/libexec/cli" --strip-components=1

    test -x "$out/libexec/desktop/t3code"
    test -x "$out/libexec/cli/t3"

    makeWrapper ${lib.getExe runtime} "$out/bin/t3code-desktop" \
      --unset ELECTRON_RUN_AS_NODE \
      --add-flags "$out/libexec/desktop/t3code"
    makeWrapper ${lib.getExe runtime} "$out/bin/t3" --add-flags "$out/libexec/cli/t3"
    substituteInPlace "$out/share/applications/t3code.desktop" \
      --replace-fail '"/opt/T3 Code (Beta)/t3code"' "$out/bin/t3code-desktop"
  ''
