# @file flake.nix
# @brief 提供常用软件的 Nix 包
# @author modolet <y@xxyx.io>
# @date 2026-11-27
{
  description = "Software packages for NixOS";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { nixpkgs, ... }:
    {
      packages.x86_64-linux =
        let
          pkgs = import nixpkgs {
            system = "x86_64-linux";
            config.allowUnfreePredicate =
              pkg:
              builtins.elem (nixpkgs.lib.getName pkg) [
                "antigravity-cli"
                "antigravity-hub"
                "feishu"
              ];
          };
          sources = builtins.fromJSON (builtins.readFile ./pkgs/sources.json);
          codex = pkgs.callPackage ./pkgs/codex.nix { release = sources.codex; };
        in
        import ./pkgs/antigravity.nix { inherit pkgs sources; }
        // {
          inherit codex;
          feishu = pkgs.callPackage ./pkgs/feishu.nix { release = sources.feishu; };
          t3code = pkgs.callPackage ./pkgs/t3code {
            inherit codex;
            release = sources.t3code;
          };
        };
    };
}
