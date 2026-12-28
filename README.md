# ASA 中英双语汉化包

## 玩家客户端

[下载最新版 ASA-zh.zip](https://github.com/TBro1998/ASA-Translation/releases/latest/download/ASA-zh.zip)。关闭游戏，移走旧的社区汉化和字体补丁，保留游戏原版文件。将 ZIP 内同名的 .pak、.ucas 和 .utoc 一起放到 Steam 版 ASA 的 ShooterGame/Content/Paks 目录，再用简体中文启动。Release 也提供相同的三个独立文件。请使用同一版本的整套文件。

物品显示为石头[Stone]，生物显示为渡渡鸟(Dodo)。游戏、模组和引擎界面使用简体中文，部分服务器生成的文字可能仍为英文。

从 v1.3.0 起，Release 还提供译文、运行时字体与引擎文本、离线字库、资源索引四个 Zstd 分包。支持分包的工具可按需下载。手动安装请使用上方 ZIP。

## 专用服务器

[下载服务端 ShooterGame-WindowsServer_ArkFGF_P.pak](https://github.com/TBro1998/ASA-Translation/releases/latest/download/ShooterGame-WindowsServer_ArkFGF_P.pak)。停服后将这个文件放入服务端的 ShooterGame/Content/Paks，以 `-culture=zh` 启动。服务端包仅含简体中文 ShooterGame.locres，与客户端共用同一份双语词条。玩家端的字体和图鉴由客户端包提供。

## 资源与构建

译文来自 [IAMQHQQ/ASA-Translation](https://github.com/IAMQHQQ/ASA-Translation)。感谢凄海千秋、Z.Nzy 及各位社区贡献者。引擎本地化和已烘焙的离线字体、距离场字体及伤齿龙图鉴来自 [V10.3 双语补丁](https://my.feishu.cn/wiki/ZipZwbSwZipThMkiFrHcibeCn6e)。七处运行时字体采用 [Noto Sans SC](https://github.com/notofonts/noto-cjk)，许可见 OFL-NotoSansSC.txt。

修改 JSONC 并推送 main 即可在 Actions 获取测试包。推送新的 v 开头标签，或在 GitHub 创建带新标签的正式 Release，即可自动发布。工作流使用 Python 3.14 和 repak v0.2.3。分包文件名包含解压后的字节数和 SHA-256，构建时验证压缩往返和重复打包的一致性。工作流编译一次译文，分别打包并解包核对服务端和客户端 PAK。客户端额外组装字体与引擎文本，按文件名顺序合并 resources/Fonts.ucas.* 分片，校验完整 IoStore 数据和配套索引 Fonts.utoc，再生成 ZIP。更换烘焙资源时需同时更新这对文件及 package_patch.py 的校验值。
