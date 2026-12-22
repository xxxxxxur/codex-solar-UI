// File previews and the desktop renderer use the exact same camera calibration.
// Pack the Z comparisons once; no second, drifting video clock is needed.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL(".", import.meta.url)));
const shots = {};
for (const name of ["Luna", "Terra", "Sol", "Astra"]) {
  const { basis, glass, crop, beacon } = JSON.parse(readFileSync("media/" + name + ".json", "utf8"));
  const mask = readFileSync("media/" + name + ".mask", "base64");
  shots[name] = { basis, glass, crop, beacon, mask };
}
writeFileSync("planes.js", "const planes = " + JSON.stringify(shots, null, 2) + ";\n");
