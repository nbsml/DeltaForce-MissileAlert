# 三角洲行动 - 巡飞弹来袭预警系统

基于 YOLO 的实时小地图目标检测与 HUD 方向指示工具。  
纯屏幕截图识别，**不修改游戏文件、不注入游戏进程**。

---

## ⚠️ 免责声明

- 本项目**仅供编程技术交流与人工智能学习**，不得用于任何违反游戏条款的用途。
- 使用本工具可能违反《三角洲行动》用户协议，**存在账号被封禁的风险**。使用者需**自行承担一切后果**，开发者不承担任何责任。
- **严禁将本工具或任何衍生版本用于非法转售、商业盈利**。一经发现，开发者保留追究相关责任的权利。

---

## 🎮 功能特性

- 🔴 **30° 方向弧实时指示**：巡飞弹来袭方向一目了然，逻辑与导弹来袭一致，使用无割裂感
- 🔊 **声音 + 文字双重预警**：屏幕下方 1/4 处红底白字警告，配合自定义警报音频
- 🧠 **YOLO11 目标检测**：支持 n/s/m 三个版本，按显卡性能自由选择
- ⚡ **连续帧确认防误报**：支持连续两帧检测到目标才触发报警，大幅降低误识别
- 🖥️ **多显示器支持**：可指定截取的游戏所在显示器
- 🎛️ **全中文配置文件**：所有参数通过 `config.ini` 修改，无需触碰代码
- 📸 **自动保存识别截图**：方便收集样本，持续优化模型
- 🖱️ **透明 HUD + 鼠标穿透**：不遮挡游戏画面，零干扰

---

## 环境要求

| 项目     | 说明                                                         |
| -------- | ------------------------------------------------------------ |
| 操作系统 | Windows 10 / 11                                              |
| Python   | 3.10 及以上（推荐3.12.10）                                   |
| GPU      | **NVIDIA 显卡（推荐）**，已测试通过；Intel / AMD 显卡 / 核显 未实测，理论上应可运行 CPU 推理 |

---

## 📥 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置参数

用文本编辑器打开 `config.ini`，根据你的分辨率和显卡修改：

- 屏幕分辨率和小地图坐标（提供 2K 和 1080p 预设）
- 模型文件（`yolo11n.pt` / `yolo11s.pt` / `yolo11m.pt`）
- 推理设备（`cuda:0` 或 `cpu`）
- 其他检测参数

### 3. 运行程序

双击 `启动.bat` 或执行：

bash

```
python missile_alert.py
```

### 4. 停止程序

在终端窗口按 `Ctrl+C` 正常退出。

### 5.模型文件下载
由于 GitHub 文件大小限制，请从以下地址下载模型并解压后放入程序目录：
- yolo11n.pt / yolo11s.pt / yolo11m.pt 下载：[蓝奏云](https://wwbgw.lanzouv.com/b01bjdly5g) 提取码: asse

------

## ⚙️ 配置说明

| 参数                    | 说明                                             |
| :---------------------- | :----------------------------------------------- |
| `width / height`        | 屏幕分辨率，需与系统显示设置一致                 |
| `map_x1 / y1 / x2 / y2` | 小地图在屏幕上的像素坐标，可使用截图工具测量     |
| `model_file`            | 使用的 YOLO 模型文件名                           |
| `alarm_file`            | 警报音频文件路径，支持相对/绝对路径              |
| `interval`              | 检测间隔（秒），越小响应越快但资源占用越高       |
| `cooldown`              | 两次报警冷却时间（秒）                           |
| `confidence`            | 置信度阈值，低于此值的结果忽略                   |
| `require_consecutive`   | 是否启用连续两帧确认                             |
| `device`                | 推理设备，`cuda:0` 为第一块 N 卡，`cpu` 为处理器 |
| `monitor_index`         | 显示器索引                                       |
| `save_screenshots`      | 是否保存检测截图                                 |
| `save_dir`              | 截图保存文件夹                                   |

------

## 📁 文件结构

text

```
├── missile_alert.py          # 主程序
├── config.ini                # 配置文件
├── requirements.txt          # Python 依赖
├── 启动.bat                  # 一键启动脚本
├── README.md                 # 本文件
├── yolo11n.pt                # 轻量模型
├── yolo11s.pt                # 均衡模型（推荐）
├── yolo11m.pt                # 高精度模型
└── 警报.m4a                  # 默认警报音频
```



------

## 🛠️ 自定义模型

本项目附带了三种基于 YOLO11 训练的巡飞弹检测模型。如果你希望用自己的数据训练更精准的模型，请参考：

1. 准备小地图截图数据集，使用 LabelImg 标注巡飞弹目标。
2. 使用 Ultralytics 框架进行训练（仓库中不提供训练脚本，可自行编写）。
3. 将训练好的 `.pt` 文件放入程序目录，修改 `config.ini` 中的 `model_file` 即可。

------

## 🐞 常见问题

**Q：运行报错 `AssertionError: Torch not compiled with CUDA enabled` 怎么办？**
A：这是因为当前 PyTorch 为 CPU 版本，但 `config.ini` 中 `device` 被设置为 `cuda:0`。
解决方法有两种：

1. 将 `config.ini` 中的 `device` 改为 `cpu`。
2. 若有 NVIDIA 显卡，安装 CUDA 版 PyTorch（示例：`pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124`）。
   程序会自动检测 CUDA 可用性，建议安装 GPU 版以获得最佳体验。

**Q：启动后提示找不到模型文件？**
A：请检查 `config.ini` 中的 `model_file` 是否正确，并确保对应的 `.pt` 文件存在于程序目录。

**Q：透明窗口不透明，或显示黑色背景？**
A：本工具依赖 Windows 透明窗口特性，请确保系统为 Windows 10/11，并以**管理员权限**运行可能有助于解决兼容性问题。

**Q：CPU 推理很慢怎么办？**
A：建议使用 NVIDIA 显卡并将 `device` 设为 `cuda:0`。若性能不足，可适当增大 `interval`（如 `0.08`）。

**Q：如何更换警报声音？**
A：将自己的音频文件（`.wav`/`.mp3`/`.m4a`）放入程序目录，修改 `config.ini` 中 `alarm_file` 为对应文件名即可。

------

## 👤 关于作者

本项目由 [**你碧什么栾**] 独立开发并维护。  
📺 B 站主页：[点击前往](https://space.bilibili.com/497185587)  
欢迎交流反馈，共同优化这个工具！

------

## 📜 许可证

本项目基于**MIT许可证（The MIT License）** 开源。
**严禁任何形式的非法转售或商业盈利行为。**

------

## 🙏 致谢

- [Ultralytics](https://github.com/ultralytics/ultralytics) 提供的 YOLO 框架
- [mss](https://github.com/BoboTiG/python-mss) 高性能屏幕捕获库
- [pygame](https://www.pygame.org/) 音频播放
- [DeepSeek](https://www.deepseek.com) 在模型优化与代码重构过程中的技术支持
- 三角洲行动玩家社区