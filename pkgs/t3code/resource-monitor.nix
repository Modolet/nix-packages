# @file resource-monitor.nix
# @brief 构建 T3 Code 原生资源监控 sidecar
# @author modolet <y@xxyx.io>
# @date 2026-12-16
{
  release,
  rustPlatform,
  t3code-unwrapped,
}:

rustPlatform.buildRustPackage {
  pname = "t3code-resource-monitor";
  inherit (t3code-unwrapped) version src;

  sourceRoot = "${t3code-unwrapped.src.name}/native/resource-monitor";

  cargoHash = release.cargoHash;

  meta = {
    description = "Native resource diagnostics sidecar for T3 Code";
    inherit (t3code-unwrapped.meta)
      homepage
      changelog
      license
      platforms
      ;
    mainProgram = "t3-resource-monitor";
  };
}
