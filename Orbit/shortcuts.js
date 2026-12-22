// Windows Script Host, not Node. Installation is portable: no registry
// entries, startup tasks, or replacement of the packaged Codex shortcut.
var shell = new ActiveXObject("WScript.Shell");
var files = new ActiveXObject("Scripting.FileSystemObject");
var folder = files.GetParentFolderName(WScript.ScriptFullName);
var launcher = files.BuildPath(folder, "Codex + Orbit.exe");
var marker = "OrbitCabin - Codex + Orbit";
var action = WScript.Arguments.Item(0);
var destinations = ["Desktop", "Programs"];
var links = [];

if (action !== "install" && action !== "uninstall") WScript.Quit(2);
if (action === "install" && !files.FileExists(launcher)) {
  WScript.Echo("Missing Codex + Orbit.exe. Extract the complete archive first.");
  WScript.Quit(1);
}

// Validate both destinations before writing. An older release can be
// upgraded, but its uninstaller must not remove the newer shortcut.
for (var i = 0; i < destinations.length; i++) {
  var path = files.BuildPath(shell.SpecialFolders(destinations[i]), "Codex + Orbit.lnk");
  var exists = files.FileExists(path);
  if (!exists && action === "uninstall") continue;
  var link = shell.CreateShortcut(path);
  if (exists && link.Description !== marker) {
    WScript.Echo("Unrelated shortcut, left unchanged: " + path);
    if (action === "install") WScript.Quit(1);
    continue;
  }
  if (action === "uninstall" && link.TargetPath.toLowerCase() !== launcher.toLowerCase()
      && link.TargetPath.toLowerCase() !== files.BuildPath(folder, "Orbit.cmd").toLowerCase()) continue;
  links.push({ path: path, link: link });
}

for (var j = 0; j < links.length; j++) {
  var entry = links[j];
  if (action === "uninstall") {
    files.DeleteFile(entry.path, false);
    WScript.Echo("Removed: " + entry.path);
  } else {
    entry.link.TargetPath = launcher;
    entry.link.WorkingDirectory = folder;
    entry.link.Description = marker;
    entry.link.IconLocation = launcher + ",0";
    entry.link.WindowStyle = 1;
    entry.link.Save();
    WScript.Echo("Created: " + entry.path);
  }
}
if (action === "install") {
  WScript.Echo("Exit Codex from the tray, then open Codex + Orbit. Keep this folder in place.");
} else {
  WScript.Echo("Exit Codex from the tray and reopen the original app. You can now delete this folder.");
}
