# nix-packages

用于 NixOS 的高频更新第三方软件包，当前支持 `x86_64-linux`。

| Flake 包 | 桌面命令 | CLI 命令 |
| --- | --- | --- |
| `antigravity-cli` | — | `agy` |
| `antigravity-hub` | `antigravity` | — |
| `codex` | — | `codex` |
| `feishu` | `bytedance-feishu` | — |
| `t3code` | `t3code-desktop` | `t3` |

`antigravity-hub` 会在 `Antigravity-Chinese-Localization` 存在同版本正式发布时自动合入对应的 `app.asar` 汉化补丁，未发布匹配版本时回退到官方自带界面。

```sh
nix run github:Modolet/nix-packages#t3code
nix run github:Modolet/nix-packages#codex
```

在 NixOS 或 Home Manager flake 中加入输入，使用现有的 nixpkgs 版本。

```nix
inputs.nix-packages = {
  url = "github:Modolet/nix-packages";
  inputs.nixpkgs.follows = "nixpkgs";
};
```

在 Home Manager 模块里把需要的软件包加入 `home.packages`。其中 `inputs` 由 `extraSpecialArgs` 传入。

```nix
{ inputs, pkgs, ... }:
{
  home.packages = with inputs.nix-packages.packages.${pkgs.stdenv.hostPlatform.system}; [
    t3code
    codex
  ];
}
```

GitHub Actions 每天检查上游正式版。更新器读取 GitHub Releases、Antigravity 官方发布清单与飞书 Linux 下载接口，固定下载地址和 SHA-256。每个包独立构建，构建通过的更新会提交到默认分支。上游查询失败或构建失败的包会保留当前版本，详情显示在该次 Actions 日志。也可以手动运行 **Update package versions**。

使用方通过 `nix flake update nix-packages` 刷新输入，再重建配置。
