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
          pkgs = nixpkgs.legacyPackages.x86_64-linux;
          sources = builtins.fromJSON (builtins.readFile ./pkgs/sources.json);
        in
        {
          t3code = pkgs.callPackage ./pkgs/t3code.nix { release = sources.t3code; };
          orca = pkgs.callPackage ./pkgs/orca.nix { release = sources.orca; };
        };
    };
}
