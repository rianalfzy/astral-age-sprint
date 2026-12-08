// Hand in the eight-still keyframe sheet made from video.mp4.
// Copies keyframes.jpg beside this file to the output entry image.
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
const out = join(outDir, "entry.png");
mkdirSync(outDir, { recursive: true });
copyFileSync(join(here, "keyframes.jpg"), out);
console.log(out);
