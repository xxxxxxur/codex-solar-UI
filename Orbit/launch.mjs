// Windows, Node 22+. The companion serves no network requests. Media is moved
// to the verified desktop renderer as Blob parts; never accept a path from it.
import { execFileSync } from "node:child_process";
import { readFileSync, mkdirSync, existsSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { isEligibleCodexTarget } from "./prism/target-filter.mjs";

process.chdir(dirname(fileURLToPath(import.meta.url)));
const scenes = ["Luna", "Terra", "Sol", "Astra"];
const read = (path) => readFileSync(path, "utf8").replace(/^\uFEFF/, "");
const helperDir = join(process.env.LOCALAPPDATA, "OrbitCabin");
const helper = join(helperDir, "OrbitWindow.exe");
const scripts = ["planes.js", "signals.js", "projection.js", "instruments.js", "ignition.js", "orbit.js"]
  .map(read)
  .join("\n");
const styles = read("host.css");
const panel = read("panel.css");
const bundle =
  "(()=>{ const hostStyle=" +
  JSON.stringify(styles) +
  ";const panelStyle=" +
  JSON.stringify(panel) +
  ";" +
  scripts +
  "\nreturn window.__orbitCabin.request();})()";

function prepare() {
  const sources = ["Windows.cs", join("prism", "win-codex-native.cs")];
  if (existsSync(helper) && sources.every((file) => statSync(file).mtimeMs < statSync(helper).mtimeMs))
    return;
  mkdirSync(helperDir, { recursive: true });
  const compiler = join(process.env.SystemRoot, "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe");
  execFileSync(compiler, ["/nologo", "/target:exe", "/out:" + helper, ...sources], {
    windowsHide: true,
    stdio: "inherit",
  });
}
function probe(action = "check") {
  return execFileSync(helper, [action], { windowsHide: true, encoding: "utf8", timeout: 12000 }).trim();
}
async function localJSON(base, route) {
  const response = await fetch(base + route, { redirect: "error", signal: AbortSignal.timeout(2500) });
  if (!response.ok) throw Error("桌面接口不可用");
  return response.json();
}

async function connect(target, port) {
  const url = new URL(target.webSocketDebuggerUrl);
  if (
    url.origin !== "ws://127.0.0.1:" + port ||
    url.username ||
    url.password ||
    !/^\/devtools\/page\/[a-f0-9-]+$/i.test(url.pathname)
  )
    throw Error("窗口端点不匹配");
  const socket = new WebSocket(url);
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      socket.close();
      reject(Error("连接超时"));
    }, 4500);
    socket.onopen = () => {
      clearTimeout(timer);
      resolve();
    };
    socket.onerror = () => {
      clearTimeout(timer);
      reject(Error("未能连接窗口"));
    };
  });
  let next = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const { id, result, error } = JSON.parse(data);
    if (!pending.has(id)) return;
    const { resolve, reject, timer } = pending.get(id);
    clearTimeout(timer);
    pending.delete(id);
    if (error || result?.exceptionDetails) reject(Error("窗口未能装载主题"));
    else resolve(result?.result?.value);
  };
  socket.onclose = () => {
    for (const req of pending.values()) {
      clearTimeout(req.timer);
      req.reject(Error("窗口已关闭"));
    }
    pending.clear();
  };
  function evaluate(expression) {
    return new Promise((resolve, reject) => {
      const id = ++next;
      const timer = setTimeout(() => {
        pending.delete(id);
        reject(Error("窗口无响应"));
      }, 10000);
      pending.set(id, { resolve, reject, timer });
      socket.send(
        JSON.stringify({ id, method: "Runtime.evaluate", params: { expression, returnByValue: true } }),
      );
    });
  }
  // Do not touch login, extension, browser or other embedded web content.
  const ready =
    'location.protocol==="app:" && location.host==="-" && ["/index.html","/detached-window.html"].includes(location.pathname) && !!document.querySelector("#root [data-app-shell-main-surface],#root [data-composer-surface-variant]")';
  async function sync() {
    let wanted = await evaluate("(" + ready + ') ? (window.__orbitCabin?.request() ?? "mount") : null');
    if (wanted === "mount") {
      wanted = await evaluate("(" + ready + ") && " + bundle);
    }
    if (!scenes.includes(wanted)) return;
    const name = JSON.stringify(wanted);
    for (const ext of ["jpg", "mp4"]) {
      const media = readFileSync(join("media", wanted + "." + ext));
      const chunk = 384 * 1024;
      for (let at = 0; at < media.length; at += chunk) {
        const part = media.subarray(at, at + chunk).toString("base64");
        const ok = await evaluate(
          "window.__orbitCabin?.receive(" +
            name +
            ',"' +
            ext +
            '","' +
            part +
            '",' +
            (at === 0) +
            "," +
            (at + chunk >= media.length) +
            ")",
        );
        if (!ok) return;
      }
    }
    console.log("已装载：" + wanted);
  }
  return { socket, sync, remove: () => evaluate("window.__orbitCabin?.dispose()") };
}

async function main() {
  prepare();
  const checkOnly = process.argv.includes("--check");
  const state = probe(checkOnly ? "check" : "start");
  if (checkOnly) {
    console.log(
      /^\d/.test(state)
        ? "已验证本机客户端"
        : state === "running"
          ? "客户端正在运行，未启用主题接口。"
          : "客户端未启动。",
    );
    return;
  }
  if (state === "running") {
    console.log("请保存工作，从系统托盘彻底退出 ChatGPT，再运行 Orbit.cmd。不会关闭当前会话。");
    process.exitCode = 1;
    return;
  }
  console.log(
    "Orbit  /  本地主题正在运行。Alt + Shift + O 打开设置。保持本窗口运行，Ctrl+C 卸载当前主题。",
  );
  const active = new Map();
  let misses = 0,
    stopping = false,
    lastVerified = "";
  process.once("SIGINT", async () => {
    stopping = true;
    await Promise.allSettled(
      [...active.values()].map(async (client) => {
        await client.remove();
        client.socket.close();
      }),
    );
    process.exit(0);
  });
  while (!stopping) {
    // Avoid spawning a helper on every idle frame: a previously verified, open
    // socket is bound to that process. Recheck ownership before any new connection.
    const info =
      active.size && [...active.values()].some((c) => c.socket.readyState === 1) ? lastVerified : probe();
    const [port, path] = info.split(" ");
    if (!path) {
      if (++misses > 18) {
        if (!active.size) throw Error("未找到可验证的本地窗口。请检查客户端版本。");
        break;
      }
      if (active.size && info === "closed") break;
      await delay(1100);
      continue;
    }
    try {
      const base = "http://127.0.0.1:" + port;
      const version = await localJSON(base, "/json/version");
      if (version.webSocketDebuggerUrl !== "ws://127.0.0.1:" + port + path) throw Error("窗口验证失败");
      const pages = (await localJSON(base, "/json/list")).filter(isEligibleCodexTarget);
      const ids = new Set(pages.map((p) => p.id));
      for (const [id, client] of active) {
        if (!ids.has(id) || client.socket.readyState !== 1) {
          client.socket.close();
          active.delete(id);
        }
      }
      for (const target of pages) {
        if (!active.has(target.id)) {
          if (probe() !== info) throw Error("请重新验证客户端");
          lastVerified = info;
          active.set(target.id, await connect(target, port));
        }
        await active.get(target.id).sync();
      }
      if (pages.length) misses = 0;
      else if (++misses > 24) throw Error("未找到 ChatGPT 对话页");
    } catch (err) {
      if (++misses >= 10) throw err;
    }
    await delay(700);
  }
  for (const client of active.values()) client.socket.close();
}
main().catch((err) => {
  console.error("Orbit: " + err.message);
  process.exit(1);
});
