# Orbit · 领航观景舱

为 Windows 版 ChatGPT / Codex 桌面客户端制作的非官方动态主题。Astra 站在舷窗前，任务环围绕她面前的光点展开。切换模型可以改变窗外景色，暂停壁纸后，玻璃上的仪表仍能独立运行。

![四幕实景：左上 Luna、右上 Terra、左下 Sol、右下 Astra](Orbit/Scenes.jpg)

固定到开始菜单：运行 Install.cmd 后，在开始菜单搜索「Codex + Orbit」，右键选择「固定到“开始”」。也可直接右键解压后的 Codex + Orbit.exe 固定。请保留整个文件夹，卸载前先取消固定。

## 开始使用

**只看壁纸**：将仓库下载并解压，用支持 WebGL 2 的现代浏览器打开 [Orbit/index.html](Orbit/index.html)。四幕视频和遮挡数据已打包，无需安装 Blender 或运行构建命令。独立预览不连接客户端，日志和统计留空。

**用作会话背景**：需要 Windows、Node.js 22.4 或更高版本和系统自带的 .NET Framework 编译器。已在桌面包 OpenAI.Codex 26.1215.9514.0 上适配。客户端升级可能影响布局和状态识别。

> 启动器会在本机 127.0.0.1 的随机端口开启调试接口。其他本机进程也可能通过该接口访问客户端。请仅在可信设备上使用，且不要同时运行其他主题启动器。

1. 保存工作，从系统托盘彻底退出 ChatGPT。
2. 将文件夹放在固定位置，双击 [Install.cmd](Orbit/Install.cmd)，再从桌面或开始菜单打开 **Codex + Orbit**。每次从这里启动都会同时加载主题，启动器在后台运行，不打开命令行窗口。首次运行会编译本地窗口助手。也可以免安装运行 [Orbit.cmd](Orbit/Orbit.cmd)。
3. 点击会话右上角的行星，选择场景，或开启「跟随模型」。旁边的箭头可将消息和输入框一起左移，为人物和投影让出空间；再点一次恢复居中。

原版图标不变，不会自动加载主题。要卸载，请从托盘退出客户端，运行 [Uninstall.cmd](Orbit/Uninstall.cmd) 移除快捷方式，再用原图标启动。仅隐藏主题不会关闭调试接口。

## 四个轨道，两个播放开关

| 场景 | 窗外景观 |
| --- | --- |
| Luna | 冷蓝月面、基地与低轨船坞 |
| Terra | 地球云海、垂直太空电梯与轨道环 |
| Sol | 暖橙逆光下的恒星采集阵列 |
| Astra | 淡紫星门与深空环世界 |

| 快捷键 | 操作 |
| --- | --- |
| Alt + Shift + O | 打开或关闭设置 |
| Alt + Shift + P | 播放或暂停壁纸 |
| Alt + Shift + H | 播放或暂停 HUD 和任务环 |

背景暗化同时作用于视频、HUD 和辉光。会话底色与磨砂单独调节。切换思考强度时，罗盘、交叉轨道、光圈与日冕会连续变形。[观看切换演示](Orbit/HUD-Motion.mp4)

工作日志只记录客户端可见的任务状态，不展示或推测内部推理。文件列表来自客户端上报的路径或当前会话的文件引用，不扫描磁盘。客户端未提供的额度和用量显示为「—」。

## 开发与重渲

- [Orbit/](Orbit/) 包含独立播放器、桌面启动器与四幕媒体。每幕 1920 × 1080、30 fps、15 秒。
- [signals.js](Orbit/signals.js) 读取客户端状态；[instruments.js](Orbit/instruments.js) 绘制仪表；[projection.js](Orbit/projection.js) 负责透视与逐帧遮挡。
- [Source/](Source/) 包含 Blender 与合成脚本。Eevee 渲染人物颜色，Cycles 提供背景、人物透明通道及深度。对比：[Terra](Orbit/Terra-Comparison.jpg) · [Sol](Orbit/Sol-Comparison.jpg)。
- 在仓库根目录运行 `node Orbit/launch.mjs --check` 可检查客户端连接状态。更新相机参数或遮挡文件后，运行 `node Orbit/build.mjs` 重建投影数据。

仓库提供运行主题所需的全部媒体，不包含大型 Blender 工程、原始纹理和历代制作素材。重新渲染还需本地 Cabin 工程和 Voyage 交通图层，详见 [使用与重渲指南](Orbit/README.md)。

## 授权与致谢

- **角色形象**：Astra 的角色形象来自 **ZipZipPipe**，受非商用协议约束，仅限非商业使用。模型和插件的 MIT 许可均不包含角色形象的商业使用权。
- **插件代码**：Orbit 插件本身的原创代码采用 [MIT 许可证](LICENSE)。
- **3D 模型与绑定**：由 **ardrxrd** 制作，源自 [xxxxxxur/GPT_Astra_--_blender--](https://github.com/xxxxxxur/GPT_Astra_--_blender--)，采用 [MIT 许可证](LICENSE-MODEL)。
- **第三方组件**：Windows 启动器使用了 [Codex Prism](https://github.com/XiGuaOhh/codex-prism/tree/98d1c95369462f023b6ad519edfd2980ef63d44c) 的 `win-codex-native.cs` 和 `target-filter.mjs`。这两个文件保留 [GPL-3.0-only](Orbit/prism/LICENSE) 许可，包含它们的组合版本不能仅按 MIT 分发。
