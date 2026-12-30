# BigBlueFish 个人版 · 来源与许可

本应用为非官方桌宠，仅供个人非商业使用，不代表 DeepSeek、微软或原作者。

- 桌宠基础组件源自 [MerZlin/dsh-pet-indesktop](https://github.com/MerZlin/dsh-pet-indesktop/tree/59c8bda3d1078155564267fbcb34fff9d2d80aff)，v4.4.0，Copyright (c) 2026 Merzlin，MIT。使用独立的应用入口、交互界面、语音和打包流程，未修改所附上游源码。完整许可与上游第三方声明见安装目录 `_internal/upstream/`。
- 深深（小鲸鱼）角色 OC「溟月」由画师上善无形创作，社区整理素材，来源 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)。V2 选用 MerZlin 整理的 [shenshen 2.0.0 base 动画包](https://github.com/MerZlin/dsh-pet-indesktop/releases/tag/assets-v1) 中的 100 组 WebP 动画、角色图标和从待机帧裁切的头像，保留原作者署名。角色素材按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 要求使用，禁止商用，衍生素材须以相同方式共享。
- 「深深原创」中的深海跃迁、接住流星、月牙摇篮、心动纸飞机及其预览为上述角色素材的衍生作品。BigBlueFish 对原角色帧重新选帧、编排时序与运动轨迹，并绘制水面、尾鳍、流星、月牙和纸飞机等元素。衍生动画及预览同样按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 共享。
- V2.2「节日奇遇」中的春联贴歪啦、年年有鱼、龙舟小鼓手、月宫捣药师、鱼尾小饺子、圣诞袜大冒险沿用上述角色原画，重新编排动作、绘制节日道具和特效。六段动画及 GIF、总览图同样按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 共享。
- V3.0「桌沿有海」及后续「给小鲸鱼留一盏灯」复用上述原画与动作。BigBlueFish 在运行时绘制潮汐邮局、纸拖鞋、纸帽、鲸鱼、下潜小画、手账、小鱼灯、海雾、两幕剧场的布景与道具、番外「小鲸鱼捞星星」的海底与星图及「潮汐星图册」的纪念卡。包含原角色的画面和预览同样按 CC BY-NC-SA 4.0 共享。
- 分享版将待机以外的动画帧缩放并重新编码为有损 WebP，保留原时序与署名，仍按 CC BY-NC-SA 4.0 共享。
- 本地识别使用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 和 [SenseVoiceSmall](https://github.com/FunAudioLLM/SenseVoice) 的 INT8 模型、词表与测试样音。模型包随附的 `LICENSE` 指向 [FunASR 模型条款](https://github.com/modelscope/FunASR#license)，随模型原样保留。
- 界面使用动态链接的 [Qt for Python / PySide6](https://www.qt.io/qt-for-python)，不修改 Qt 库。在线朗读通过 [edge-tts](https://github.com/rany2/edge-tts) 调用微软在线语音，离线回退使用 Windows SAPI。相关软件、模型与服务适用各自的许可和条款。
