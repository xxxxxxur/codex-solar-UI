# Orbit · ChatGPT 观景舱

[直接预览](index.html) · [四幕对照](Scenes.jpg) · [Windows 启动器](Orbit.cmd)

直接用浏览器打开 `index.html` 可以看四幕动画、切换背景、暂停。预览不连接客户端，日志和用量会留空。

![观景舱独立预览](Preview.jpg)

同帧对照：[Terra](Terra-Comparison.jpg) · [Sol](Sol-Comparison.jpg)。左侧为纯 Cycles，右侧为当前的 Eevee 人物与 Cycles 背景。

固定到开始菜单：运行 Install.cmd 后，在开始菜单搜索「Codex + Orbit」，右键选择「固定到“开始”」。也可直接右键解压后的 Codex + Orbit.exe 固定。请保留整个文件夹，卸载前先取消固定。

## 在 Windows 桌面端使用

适配本机的 ChatGPT（MSIX 包 `OpenAI.Codex`，26.1218.5643.0），需要 Node.js 22.4+ 和系统自带的 .NET Framework 编译器。本机使用 Node.js 24。无需管理员权限。

1. 保存工作，在系统托盘退出 ChatGPT。仅关窗口可能仍在后台运行。
2. 将文件夹放在固定位置，双击 `Install.cmd`，再从桌面或开始菜单打开 **Codex + Orbit**。从该入口启动时会自动加载主题，启动器在后台运行，不打开命令行窗口。原版图标不变。也可免安装运行 `Orbit.cmd`。首次运行会把本地窗口助手编译到 `%LOCALAPPDATA%\OrbitCabin`。不要另开其他主题启动器。
3. 点会话右上角的**行星**直接打开设置，或按 **Alt + Shift + O**。再次点击、点外部或按 Esc 关闭。投影始终在会话背景上运行，不占用侧栏，不拦截文字选择、滚轮或 Windows 顶栏拖动。
4. 选择 Luna、Terra、Sol 或 Astra。「跟随模型」仅识别模型控件中的这四个名字，无法识别时保留上一幕，首次默认 Terra。换背景不会切换模型。
5. **Alt + Shift + P** 暂停/播放壁纸，**Alt + Shift + H** 单独暂停/播放 HUD 和任务环。壁纸停在哪一帧，投影就沿用那一帧的光点和遮挡。暂停 HUD 只冻结动效；实际任务、文件及用量仍然更新。系统选择减少动态时，壁纸默认暂停。
6. 「背景暗化」从 0% 到 85%，同步压低壁纸、玻璃 HUD 和辉光亮度。「会话底色」和「会话磨砂」调节正文衬底，不作用于 HUD。仪表直接以发光线条叠印在舷窗上。
7. **Project Astra 开屏**：窗口首次显示时，图标描线发光，光圈在 5 秒内展开到当前壁纸和会话。点击或按键可跳过。在行星设置里可关闭「启动开屏」或「重播开屏」。系统启用减少动态时不自动播放。

**本机访问范围**：启动器借助临时调试端口（127.0.0.1，随机端口）连接桌面窗口，检查端口所属应用和窗口类型，不改写安装包。其他本机进程也可能通过这个接口读取或操作客户端。只在可信的电脑上使用。若不需要此接口，请用独立预览。

**还原**：显示设置中的「还原客户端外观」隐藏主题，快捷键可重新开启。启动器中按 Ctrl+C 可卸载当前主题。要卸载快捷方式，请从托盘彻底退出 ChatGPT，双击 `Uninstall.cmd`，再用原快捷方式启动。卸载不会删除解压目录、会话、主题偏好或共享窗口助手。

如果启动器提示已有客户端，先确认托盘状态。在 Orbit 目录执行 `node launch.mjs --check` 只检查状态，不启动或关闭客户端。版本升级可能改变窗口或状态标记；如未连接，请保留启动器报错和版本号。

## 读懂投影

- **≈ TPS** 每约 180 毫秒采样一次，只估算最近 3 秒内可见回复的连续输出速度。按字符类型估算 token 数，不是服务端解码速率。工具开始、切换消息或超过 0.9 秒没有增量时清空样本，等待下一段输出；不足 0.45 秒显示「—」。
- **CACHE** 是会话累计缓存输入 token 占总输入 token 的比例。点击行星可看命中和未命中数量。没有报告时显示「—」。

- 日志时间是本机观察到活动的时刻。只按当前会话的可见活动标签和客户端任务状态记录，不生成推理过程。只有忙碌标志时显示「正在处理」。切换会话时清空日志。
- 任务开始时，Astra 面前的光环展开，运行中不同方向的刻度持续旋转，结束时收起。联网、编程、生图、文件处理分别切换为星图、滚动代码、画框和目录图形。环内代码为装饰。
- 文件树优先显示本轮客户端明确上报的读取或变更路径，舷窗投影显示最近 4 项，打开设置展开列表可查看最近 12 项。没有上报路径时，仅列出当前会话的可见文件链接并标为「会话引用」。不从命令文本猜路径，不扫描磁盘或读取文件内容。
- [思考强度动效预览](HUD-Motion.mp4)：从低到极高，中央依次呈现罗盘、交叉轨道、分段光圈与日冕，最大档再展开八芒星。待机时也会响应切换。Fast 增加暖色追光箭头，Persistent 展开长轨和外圈刻度，显示最多六行日志。模式可叠加。
- 额度环显示客户端报告的剩余比例，有多个周期时在设置内点击「额度环周期」切换。上下文条优先使用界面标注，否则用最近一轮 token 数除以模型窗口。输入、输出与总量按当前会话累计。没有对应报告时显示「—」，不会用时间推算。
- 本地保存显示偏好。活动和统计只在窗口内存中保留。客户端未发布相应状态或版本不匹配时，对应读数可能一直为空。

## 更新 Blender 构图后重渲

四幕均从 `Cabin/<幕名>/<幕名>.blend` 直接读取，输出在 [media](media/)（每幕 1920 × 1080，30 fps，15 秒）。人物颜色由 Eevee 逐帧渲染（32 采样），采用 Cycles 人物透明通道（24 采样上限）裁掉多余舱内物体。背景和转动部件保留 Cycles，转动部件每帧最多 12 采样。两个引擎使用相同相机和 450 帧的动作。投影根据保存的相机和舱窗几何做透视变换，跟随光点，不烘进视频。

每幕的 `.depth.zip` 包含玻璃、舱内固定前景和逐帧人物裁切区的 Z 深度（16 位 PNG，毫米，65535 表示超出范围；坐标见压缩包中的 `layout.json`）。`.mask` 保存直接比较浮点 Z 通道得到的遮挡，构建时打入 `planes.js`。播放时按视频帧时间选择遮挡，连同辉光一起裁切，不必同步第二个播放器。

如需再次更新，在项目根目录执行以下 PowerShell。需 Blender 4.5、NVIDIA OptiX / NVENC、uv、Node.js 及原项目的 Voyage 交通图层。会替换 Orbit 的四幕媒体和投影参数，不保存改动到 .blend。若人物移动到现有渲染裁切区域外，请先调整 `Source/client_plates.py` 的裁切范围。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
$cache = Join-Path $env:TEMP 'orbit-cycles'
foreach ($name in 'Luna','Terra','Sol','Astra') {
    & $blender -b --factory-startup -Y "Cabin\$name\$name.blend" --python-exit-code 1 -P Source\client_plates.py -- $cache
    if ($LASTEXITCODE) { throw "Cycles: $name" }
    & $blender -b --factory-startup -Y "Cabin\$name\$name.blend" --python-exit-code 1 -P Source\client_plates.py -- "$cache\eevee" --eevee
    if ($LASTEXITCODE) { throw "Eevee: $name" }
    uv run --with moderngl --with pillow --with imageio-ffmpeg Source\cinema.py $name client $cache Orbit\media "$cache\eevee"
    if ($LASTEXITCODE) { throw "Composite: $name" }
    uv run --with numpy --with openexr --with pillow Source\client_depth.py $name $cache Orbit\media
    if ($LASTEXITCODE) { throw "Depth: $name" }
}
node Orbit\build.mjs
```

## 授权与致谢

- **角色形象**：Astra 的角色形象来自 **ZipZipPipe**，受非商用协议约束，仅限非商业使用。模型和插件的 MIT 许可均不包含角色形象的商业使用权。
- **插件代码**：Orbit 插件本身的原创代码采用 [MIT 许可证](../LICENSE)。
- **3D 模型与绑定**：由 **ardrxrd** 制作，源自 [xxxxxxur/GPT_Astra_--_blender--](https://github.com/xxxxxxur/GPT_Astra_--_blender--)，采用 [MIT 许可证](../LICENSE-MODEL)。
- **第三方组件**：Windows 启动器使用了 [Codex Prism](https://github.com/XiGuaOhh/codex-prism/tree/98d1c95369462f023b6ad519edfd2980ef63d44c) 的 `win-codex-native.cs` 和 `target-filter.mjs`。这两个文件保留 [GPL-3.0-only](prism/LICENSE) 许可，包含它们的组合版本不能仅按 MIT 分发。
