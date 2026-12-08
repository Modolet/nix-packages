# @file antigravity.nix
# @brief 打包 Google Antigravity CLI、Hub 与 IDE 官方 Linux 发行版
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

  antigravity-ide = pkgs.callPackage (
    {
      stdenv,
      buildVscode,
      writeShellScript,
      coreutils,
      commandLineArgs ? "",
      useVSCodeRipgrep ? stdenv.hostPlatform.isDarwin,
    }:
    buildVscode {
      inherit commandLineArgs useVSCodeRipgrep;
      inherit (sources.antigravity-ide) version vscodeVersion;
      pname = "antigravity-ide";

      executableName = "antigravity-ide";
      longName = "Antigravity IDE";
      shortName = "Antigravity IDE";
      libraryName = "antigravity-ide";
      iconName = "antigravity-ide";

      src = fetchurl sources.antigravity-ide.desktop;
      sourceRoot = "Antigravity IDE";
      tests = { };
      updateScript = null;

      customizeFHSEnv =
        args:
        args
        // {
          extraBwrapArgs = (args.extraBwrapArgs or [ ]) ++ [ "--tmpfs /opt/google/chrome" ];
          extraBuildCommands = (args.extraBuildCommands or "") + ''
            mkdir -p "$out/opt/google/chrome"
          '';
          runScript = writeShellScript "antigravity-ide-wrapper" ''
            for candidate in google-chrome-stable google-chrome chromium-browser chromium; do
              if target=$(command -v "$candidate"); then
                ${coreutils}/bin/ln -sf "$target" /opt/google/chrome/chrome
                break
              fi
            done
            exec ${args.runScript} "$@"
          '';
        };

      meta = {
        mainProgram = "antigravity-ide";
        description = "Agentic development platform, evolving the IDE into the agent-first era";
        homepage = "https://antigravity.google/product/antigravity-ide";
        downloadPage = "https://antigravity.google/download#antigravity-ide";
        changelog = "https://antigravity.google/docs/changelog?tab=ide";
        license = lib.licenses.unfree;
        sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
        platforms = [ "x86_64-linux" ];
      };
    }
  ) { };
}
