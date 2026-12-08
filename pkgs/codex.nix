# @file codex.nix
# @brief 打包 OpenAI Codex 官方 Linux 预编译完整发行包
# @author modolet <y@xxyx.io>
# @date 2026-12-08
{
  lib,
  stdenv,
  fetchurl,
  autoPatchelfHook,
  installShellFiles,
  versionCheckHook,
  release,
}:
stdenv.mkDerivation (finalAttrs: {
  pname = "codex";
  inherit (release) version;

  src = fetchurl release.package;
  sourceRoot = ".";

  nativeBuildInputs = [
    autoPatchelfHook
    installShellFiles
  ];

  dontConfigure = true;
  dontBuild = true;
  dontStrip = true;

  installPhase = ''
    runHook preInstall

    mkdir -p "$out"
    cp -a bin codex-package.json codex-path codex-resources "$out/"

    test -x "$out/bin/codex"
    test -x "$out/bin/codex-code-mode-host"
    test -x "$out/bin/codex-exec-server"
    test -x "$out/codex-path/rg"
    test -x "$out/codex-resources/bwrap"
    test -x "$out/codex-resources/voice/bin/codex-voice-host"

    installShellCompletion --cmd codex \
      --bash <("$out/bin/codex" completion bash) \
      --fish <("$out/bin/codex" completion fish) \
      --zsh <("$out/bin/codex" completion zsh)

    runHook postInstall
  '';

  doInstallCheck = true;
  nativeInstallCheckInputs = [ versionCheckHook ];

  meta = {
    description = "Lightweight coding agent that runs in your terminal";
    homepage = "https://github.com/openai/codex";
    changelog = "https://raw.githubusercontent.com/openai/codex/refs/tags/rust-v${finalAttrs.version}/CHANGELOG.md";
    license = lib.licenses.asl20;
    mainProgram = "codex";
    platforms = [ "x86_64-linux" ];
    sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
})
