import fs from "node:fs";
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setDefaultPremountInSeconds(1);

// 本机装了 Chrome 就用它；没有的话 Remotion 会自己下载 Chrome Headless Shell
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
if (fs.existsSync(chrome)) {
  Config.setBrowserExecutable(chrome);
}
