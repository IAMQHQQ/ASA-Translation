# ASA 简体中文文本补丁（物品与生物中英双语）

翻译来自 [IAMQHQQ/ASA-Translation](https://github.com/IAMQHQQ/ASA-Translation)，感谢凄海千秋、Z.Nzy 和参与翻译的社区成员。[上游补丁说明](https://my.feishu.cn/wiki/ZipZwbSwZipThMkiFrHcibeCn6e)

本仓库把游戏和模组 JSONC 中的非空 SC 译文编译为简体中文 ShooterGame.locres，生成只含文本的 ASA-zh.pak。标有 Config.Item 的物品显示为石头[Stone]，标有 Config.Dino 的生物显示为渡渡鸟(Dodo)，界面和描述沿用简体中文。使用简体中文启动，先移走其他汉化补丁，保留官方资源。部分服务器生成的文字可能仍显示英文。

## 可选中文字体

`ASA-fonts.pak` 使用 [Noto Sans SC](https://github.com/notofonts/noto-cjk) 常规和粗体，覆盖游戏界面、Discord 和模组浏览器等七处运行时字体。字体按 SIL Open Font License 1.1 分发，许可见包内及附件 `OFL-NotoSansSC.txt`。只需客户端使用。

## 更新

修改词条后推送 main，Actions 会验证补丁并保留构建产物。发布一个带新标签的正式 GitHub Release 或推送 v 开头的新标签，工作流会将文本、字体包和字体许可附到对应 Release。测试版请在 GitHub 页面用非 v 前缀的新标签创建预发布。

本地用 Python 3.11 或更新版本执行 `python build.py`。
