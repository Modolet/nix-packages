# @file feishu.nix
# @brief 覆写 nixpkgs 官方飞书客户端版本与官方 Linux 发行资产
# @author modolet <y@xxyx.io>
# @date 2026-12-16
{
  feishu,
  fetchurl,
  release,
}:
feishu.overrideAttrs (old: {
  inherit (release) version;
  src = fetchurl release.desktop;
  # Feishu 7.72 no longer ships the standalone Vulcan executable.
  installPhase = builtins.replaceStrings [ "{feishu,vulcan/vulcan}" ] [ "feishu" ] old.installPhase;
  meta = old.meta // {
    mainProgram = "bytedance-feishu";
  };
})
