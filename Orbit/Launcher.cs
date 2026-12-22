using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Codex + Orbit")]
[assembly: AssemblyProduct("Codex + Orbit")]
[assembly: AssemblyVersion("1.2.0.0")]

internal static class Launcher {
    static string FindNode() {
        foreach (string dir in Environment.GetEnvironmentVariable("PATH").Split(';')) {
            string path = dir.Trim().Trim('"');
            if (!Path.IsPathRooted(path)) continue;
            string exe = Path.Combine(path, "node.exe");
            if (File.Exists(exe)) return exe;
        }
        throw new FileNotFoundException("请安装 Node.js 22.4 或更新版本，再重新打开 Codex + Orbit。");
    }

    [STAThread]
    static int Main(string[] args) {
        bool check = args.Length == 1 && args[0] == "--check";
        try {
            bool first;
            using (var instance = new Mutex(false, check ? null : @"Local\OrbitCabin.Launcher", out first)) {
                if (!check && !first) {
                    Process.Start(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),
                        "explorer.exe"), @"shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!App");
                    return 0;
                }
                var start = new ProcessStartInfo(FindNode(), check ? "launch.mjs --check" : "launch.mjs") {
                    WorkingDirectory = AppDomain.CurrentDomain.BaseDirectory,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                using (Process child = Process.Start(start)) {
                    child.WaitForExit();
                    if (child.ExitCode != 0 && !check)
                        MessageBox.Show("启动失败。请保存工作，从托盘退出 Codex 后重试。若仍失败，请运行 Orbit.cmd 查看详情。", "Codex + Orbit");
                    return child.ExitCode;
                }
            }
        } catch (Exception error) {
            if (!check) MessageBox.Show(error.Message, "Codex + Orbit");
            return 1;
        }
    }
}
