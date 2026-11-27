# @file vkd3d-proton.nix
# @brief 使用上游正式标签构建 VKD3D-Proton 原生库
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{
  vkd3d-proton,
  fetchgit,
  release,
}:
vkd3d-proton.overrideAttrs (_: {
  inherit (release) version;
  src = fetchgit (
    release.src
    // {
      name = "vkd3d-proton";
      fetchSubmodules = true;
    }
  );

  # The source tree lacks .git. Upstream already provides a version fallback.
  postPatch = ''
    substituteInPlace meson.build \
      --replace-fail "fallback : '12345678'" "fallback : '${builtins.substring 0 15 release.src.rev}'"
  '';
})
