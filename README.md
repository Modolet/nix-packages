# nix-packages

用于 NixOS 的第三方软件包，当前支持 `x86_64-linux`。

| Flake 包 | 桌面命令 | CLI 命令 |
| --- | --- | --- |
| `t3code` | `t3code-desktop` | `t3` |
| `orca` | `orca-ide-desktop` | `orca-ide` |

```sh
nix run github:Modolet/nix-packages#t3code
nix run github:Modolet/nix-packages#orca
```

在 NixOS 或 Home Manager flake 中加入输入，使用现有的 nixpkgs 版本。

```nix
inputs.nix-packages = {
  url = "github:Modolet/nix-packages";
  inputs.nixpkgs.follows = "nixpkgs";
};
```

在 Home Manager 模块里把两个包加入 `home.packages`。其中 `inputs` 由 `extraSpecialArgs` 传入。

```nix
{ inputs, pkgs, ... }:
{
  home.packages = with inputs.nix-packages.packages.${pkgs.stdenv.hostPlatform.system}; [
    t3code
    orca
  ];
}
```

GitHub Actions 每天检查上游 GitHub 正式发布。有变化时更新固定的下载地址及 SHA-256，两个包都构建通过后提交到默认分支。也可以从 Actions 手动运行 **Update package versions**。

使用方通过 `nix flake update nix-packages` 刷新输入，再重建配置。
