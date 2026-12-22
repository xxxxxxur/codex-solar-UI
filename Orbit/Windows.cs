// One-shot MSIX activation / verification. Does not close, update or modify the client.
using System;
using System.IO;

internal static class Windows {
    private const string Family = "OpenAI.Codex_2p2nqsd0c76g0";

    public static int Main(string[] args) {
        if (args.Length != 1) return 1;
        string profile = CodexPrismNative.DefaultBrowserProfile(Family);
        string endpoint = Path.Combine(profile, "DevToolsActivePort");
        if (File.Exists(endpoint) && new FileInfo(endpoint).Length < 4096) {
            var lines = File.ReadAllLines(endpoint);
            int port;
            if (lines.Length >= 2 && int.TryParse(lines[0], out port)
                && lines[1].StartsWith("/devtools/browser/", StringComparison.Ordinal)
                && CodexPrismNative.VerifyPortOwner(port, Family)) {
                Console.WriteLine(port + " " + lines[1]);
                return 0;
            }
        }
        if (CodexPrismNative.OfficialMainProcessCount(Family) > 0) {
            Console.WriteLine("running");
        } else if (args[0] == "start") {
            CodexPrismNative.Launch(Family + "!App", CodexPrismNative.ThemeArguments);
            Console.WriteLine("starting");
        } else {
            Console.WriteLine("closed");
        }
        return 0;
    }
}
