# @file desktop.nix
# @brief 打包第三方桌面应用的官方 Linux 发行资产
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{ pkgs, sources }:
let
  inherit (pkgs) appimageTools fetchurl lib;
  seafileArgs = {
    pname = "seafile-client";
    inherit (sources.seafile-client) version;
    src = fetchurl sources.seafile-client.desktop;
  };
  seafileContents = appimageTools.extract (
    seafileArgs
    // {
      postExtract = ''
        chmod u+w "$out/AppRun.wrapped"
        substituteInPlace "$out/AppRun.wrapped" \
          --replace-fail '/usr/lib/x86_64-linux-gnu/libwayland-client.so.0:/usr/lib64/libwayland-client.so.0' \
                         '${lib.getLib pkgs.wayland}/lib/libwayland-client.so.0'
      '';
    }
  );
in
{
  seafile-client = appimageTools.wrapAppImage (
    seafileArgs
    // {
      contents = seafileContents;
      extraPkgs = p: [
        p.stdenv.cc.cc.lib
        p.libnotify
      ];
      extraInstallCommands = ''
        install -Dm644 ${seafileContents}/seafile.desktop "$out/share/applications/seafile.desktop"
        ln -s seafile-client "$out/bin/seafile-applet"
        substituteInPlace "$out/share/applications/seafile.desktop" \
          --replace-fail 'Exec=seafile-applet' "Exec=$out/bin/seafile-applet"
        cp -r ${seafileContents}/usr/share/icons "$out/share/"
      '';
      meta = {
        description = "Seafile desktop sync client";
        homepage = "https://www.seafile.com/";
        license = lib.licenses.asl20;
        mainProgram = "seafile-client";
        platforms = [ "x86_64-linux" ];
      };
    }
  );

  siyuan = pkgs.callPackage ./siyuan.nix { release = sources.siyuan; };

  clash-verge-rev = pkgs.callPackage ./clash-verge-rev.nix { release = sources.clash-verge-rev; };

  feishu = pkgs.feishu.overrideAttrs (old: {
    inherit (sources.feishu) version;
    src = fetchurl sources.feishu.desktop;
    # Feishu 7.72 no longer ships the standalone Vulcan executable.
    installPhase = builtins.replaceStrings [ "{feishu,vulcan/vulcan}" ] [ "feishu" ] old.installPhase;
    meta = old.meta // {
      mainProgram = "bytedance-feishu";
    };
  });

  spotify = pkgs.spotify.overrideAttrs (old: {
    inherit (sources.spotify) version;
    src = fetchurl sources.spotify.desktop;
    nativeBuildInputs = old.nativeBuildInputs ++ [ pkgs.dpkg ];
    unpackPhase = ''
      runHook preUnpack
      dpkg-deb -x "$src" .
      runHook postUnpack
    '';
  });
}
