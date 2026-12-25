// The release people get today. The Site workflow asks GitHub for it; elsewhere it is the version in this tree.
import pkg from "../../npm/package.json";
const latest = process.env.RELEASE ? JSON.parse(process.env.RELEASE) : { tagName: `v${pkg.version}` };
export const tag: string = latest.tagName;
export const date = latest.publishedAt && new Date(latest.publishedAt).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
export const notes = `https://github.com/codeatspeed/bloodlet/releases/tag/${tag}`;
