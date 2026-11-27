# @file native.nix
# @brief 使用 nixpkgs 的系统库和虚拟化构建配方，更新上游源码
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{ pkgs, sources }:
let
  fromRelease =
    package: release:
    package.overrideAttrs (_: {
      inherit (release) version;
      src = pkgs.fetchurl release.src;
    });
in
{
  fuse3 = fromRelease pkgs.fuse3 sources.fuse3;

  linux-pam = (fromRelease pkgs.linux-pam sources.linux-pam).overrideAttrs (old: {
    # Linux-PAM 1.7.3 includes the secure-opendir backport.
    patches = builtins.filter (
      patch: (patch.name or "") != "secure-opendir-fix-error-handling.patch"
    ) old.patches;
    src = pkgs.fetchurl (sources.linux-pam.src // { passthru.tag = "v${sources.linux-pam.version}"; });
  });

  libvirt = (fromRelease pkgs.libvirt sources.libvirt).overrideAttrs (old: {
    # Since 12.9, the secret driver uses the singular option name.
    mesonFlags = map (
      flag: pkgs.lib.replaceStrings [ "-Ddriver_secrets=" ] [ "-Ddriver_secret=" ] flag
    ) old.mesonFlags;
    # 12.9 generates additional daemon logrotate files outside src/remote.
    postPatch = old.postPatch + ''
      substituteInPlace src/meson.build \
        --replace-fail "install_dir: sysconfdir / 'logrotate.d'" \
                       "install_dir: install_prefix + sysconfdir / 'logrotate.d'"
    '';
  });
}
