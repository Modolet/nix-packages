# nix-packages

用于 NixOS 的第三方软件包，当前支持 `x86_64-linux`。

| Flake 包 | 桌面命令 | CLI 命令 |
| --- | --- | --- |
| `t3code` | `t3code-desktop` | `t3` |
| `orca` | `orca-ide-desktop` | `orca-ide` |
| `codex` | — | `codex` |
| `antigravity-cli` | — | `agy` |
| `antigravity-hub` | `antigravity` | — |
| `antigravity-ide` | `antigravity-ide` | `antigravity-ide` |
| `seafile-client` | `seafile-client` | — |
| `siyuan` | `siyuan` | — |
| `clash-verge-rev` | `clash-verge` | `verge-mihomo` |
| `feishu` | `bytedance-feishu` | — |
| `spotify` | `spotify` | — |

`fuse3`、`linux-pam`、`vkd3d-proton` 和 `libvirt` 作为独立 flake 包输出。FUSE 工具位于 `fuse3.bin`。VKD3D-Proton 跟踪正式标签及其 Git 子模块，输出原生库和开发文件。Clash Verge Rev 的 DEB 包含上游服务程序，配置服务模式或 TUN 时需核对所用 NixOS 模块与上游服务的接口。`antigravity-hub` 会在 `Antigravity-Chinese-Localization` 存在同版本正式发布时自动合入对应的 `app.asar` 汉化补丁，未发布匹配版本时回退到官方自带界面。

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

在 Home Manager 模块里把需要的桌面应用加入 `home.packages`。其中 `inputs` 由 `extraSpecialArgs` 传入。

```nix
{ inputs, pkgs, ... }:
{
  home.packages = with inputs.nix-packages.packages.${pkgs.stdenv.hostPlatform.system}; [
    t3code
    orca
  ];
}
```

GitHub Actions 每天检查上游正式版。更新器读取 GitHub Releases、Antigravity 官方发布清单、飞书 Linux 下载接口、Spotify APT 索引和 libvirt 正式版标签，固定下载地址和 SHA-256。每个包独立构建，构建通过的更新会提交到默认分支。上游查询失败或构建失败的包会保留当前版本，详情显示在该次 Actions 日志。也可以手动运行 **Update package versions**。

使用方通过 `nix flake update nix-packages` 刷新输入，再重建配置。
