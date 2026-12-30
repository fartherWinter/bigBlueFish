![BigBlueFish · 深深，桌沿有海。深深抱着一颗星，戴纸帽的小鲸鱼游到了她身边。](desktop/docs/images/cover.webp)

<p align="center">
  <strong>BigBlueFish 是一款 Windows 中文桌宠。</strong><br>
  和深深一起给月亮寄信，等一封明天才会到的回信。桌面互动和海底故事都能离线玩。
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="desktop/README.md">玩法手册</a> ·
  <a href="desktop/README.md#源码构建">打包与测试</a> ·
  <a href="desktop/docs/roadmap.md">开发路线图</a> ·
  <a href="desktop/NOTICE.md">素材与许可</a>
</p>

## V3.1.0 本地候选版 · 星星跟你回家

第一次见面，选 **一起捞星星**。捞完三颗星，点「收进图册」，合上小剧场。等深深闲下来，把鼠标停在她身边约一秒。刚才的三颗星会依次亮起，在她眼前拼出你收藏的星座。

想再看看那张图，右键深深或托盘图标，直接打开 **潮汐手账**。有回信时可以先拆信，平时可以沿着最近收藏的星图出航。

## 和深深打个招呼

<img align="right" width="110" src="desktop/docs/images/hello.webp" alt="轻轻摸头，深深笑着挥手">

单击摸摸头，拖动给她换个位置，双击打开聊天。右键点深深或系统托盘图标，就能找到这些玩法：

- **表演**：从 104 组可点播的动作里挑一段。试试「深深原创 → 接住流星」，看看封面那颗星是怎么来的。
- **潮汐邮局**：选「寄给月亮」或「寄到海底」。第二天再来拆信，信里的小物件会出现在剧场里。
- **陪我潜一会儿**：选 15 或 25 分钟，深深会安静地陪你专注。上浮时，她会送你一张小画。

## 把三颗星变成一条航线

打开 **看看海底 → 捞星星**，从五颗星里依次选三颗。小鲸鱼会游过去，用鼻尖一颗颗碰亮它们。想试试图里的路线，就按 **丁香星 → 珊瑚星 → 薄荷星** 的顺序选。

| 收进图册 · 贝壳座 | 按图出航 · 星潮夜航 |
| :---: | :---: |
| <img src="desktop/docs/images/shell-card.webp" width="516" alt="贝壳座纪念卡，三颗星在暮色里连成贝壳"> | <img src="desktop/docs/images/star-voyage.webp" width="516" alt="夜航实机动图：小鲸鱼跟着纸船点亮三颗星，贝壳托起一轮小月亮"> |

点「收进图册」保存这条路线，再从纪念卡点「按图出航」。换个顺序，还能遇见小鱼座或风帆座。谢幕时点「带到聊天」，故事会追加到可编辑的草稿里，由你决定是否发送。

## 快速开始

当前仓库提供源码，GitHub 上还没有发布安装包。已经拿到安装包的朋友可以直接看[第一次使用](desktop/README.md#第一次使用)。

在 **Windows x64** 上准备好 Git、`uv` 和 `curl.exe`，打开 PowerShell 运行：

```powershell
git clone https://github.com/fartherWinter/bigBlueFish.git
cd bigBlueFish/desktop
$env:PYTHONUTF8=1
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
& .\.venv\Scripts\python.exe prepare.py
& .\.venv\Scripts\python.exe main.py
```

首次准备需要联网下载上游组件、动画和本地听写模型。动画包约 **1.49 GB**，解压后另占约 **1.4 GB**。下载中断可以重跑 `prepare.py`。以后从 `desktop` 目录运行最后一行即可。

第一次打开，选 **在桌面陪我** 或合上欢迎卡即可离线使用。想直接看第三幕，可以从「潮汐手账 → 星潮夜航」出发，无需先收集星图。已有设置或进度的用户升级后直接回到桌面。

## 聊天、语音与隐私

| 功能 | 数据去向 |
| --- | --- |
| 桌宠互动、专注、故事和星图 | 在本机运行，进度保存在本机。 |
| 按住说话 | SenseVoice 在本机把录音转成草稿，松开不会自动发送。 |
| 聊天与主动关心 | 在设置里填入自己的 DeepSeek API Key 后可用，调用会消耗 API 额度。主动关心默认开启，可关闭。 |
| 朗读回复 | 默认把待朗读文字发送给微软在线语音服务，失败时尝试 Windows 本地语音。可关闭自动朗读。 |

API Key 存在 Windows 凭据管理器中。聊天和记忆以普通文件保存在 `%LOCALAPPDATA%\BigBlueFish`。详见[使用范围与隐私](desktop/README.md#使用范围与隐私)。

## 开发与署名

项目使用 Python 3.12 和 PySide6。可从[应用入口](desktop/main.py)、[桌宠与故事代码](desktop/bluefish/)或[测试用例](desktop/tests/)开始阅读。

BigBlueFish 是非官方作品，仅供个人非商业使用。桌宠基础组件来自 [MerZlin/dsh-pet-indesktop](https://github.com/MerZlin/dsh-pet-indesktop)（MIT）。深深的角色原型「溟月」由画师**上善无形**创作，角色素材及本页衍生预览按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 共享。完整来源与各组件条款见[署名与许可](desktop/NOTICE.md)。
