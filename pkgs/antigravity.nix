# @file antigravity.nix
# @brief 打包 Google Antigravity CLI 与 Hub 官方 Linux 发行版
# @author modolet <y@xxyx.io>
# @date 2026-12-08
{ pkgs, sources }:
let
  inherit (pkgs) fetchurl lib;
in
{
  antigravity-cli = pkgs.antigravity-cli.overrideAttrs (_: {
    inherit (sources.antigravity-cli) version;
    src = fetchurl sources.antigravity-cli.cli;
  });

  antigravity-hub = pkgs.antigravity-hub.overrideAttrs (old: {
    inherit (sources.antigravity-hub) version;
    src = fetchurl sources.antigravity-hub.desktop;
    postInstall =
      (old.postInstall or "")
      + lib.optionalString (sources.antigravity-hub ? localization) ''
        install -Dm644 ${fetchurl sources.antigravity-hub.localization} \
          "$out/share/antigravity/resources/app.asar"
      '';
  });
}
