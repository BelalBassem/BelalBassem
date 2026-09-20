import { mkdir, writeFile } from "node:fs/promises";

const username = process.env.PROFILE_USERNAME || "BelalBassem";
const token = process.env.GITHUB_TOKEN;
const headers = {
  Accept: "application/vnd.github+json",
  "User-Agent": `${username}-profile-readme`,
  "X-GitHub-Api-Version": "2022-11-28",
};

if (token) headers.Authorization = `Bearer ${token}`;

const colors = {
  Java: "#b07219",
  Python: "#3572a5",
  JavaScript: "#f1e05a",
  TypeScript: "#3178c6",
  C: "#555555",
  "C#": "#178600",
  "C++": "#f34b7d",
  TSQL: "#e38c00",
  "ASP.NET": "#512bd4",
  HTML: "#e34c26",
  CSS: "#563d7c",
  Shell: "#89e051",
};

const escapeXml = (value) => value.replace(/[<>&"']/g, (character) => ({
  "<": "&lt;",
  ">": "&gt;",
  "&": "&amp;",
  '"': "&quot;",
  "'": "&apos;",
})[character]);

async function github(path) {
  const response = await fetch(`https://api.github.com${path}`, { headers });
  if (!response.ok) {
    throw new Error(`GitHub API request failed (${response.status}): ${path}`);
  }
  return response.json();
}

const repositories = await github(`/users/${username}/repos?per_page=100&type=owner&sort=updated`);
const ownedRepositories = repositories.filter((repository) => !repository.fork && repository.name !== username);
const languageSets = await Promise.all(
  ownedRepositories.map((repository) => github(`/repos/${username}/${repository.name}/languages`)),
);

const totals = new Map();
for (const languages of languageSets) {
  for (const [language, bytes] of Object.entries(languages)) {
    totals.set(language, (totals.get(language) || 0) + bytes);
  }
}

const ranked = [...totals.entries()].sort((a, b) => b[1] - a[1]);
const totalBytes = ranked.reduce((sum, [, bytes]) => sum + bytes, 0);
const visible = ranked.slice(0, 7).map(([language, bytes]) => ({
  language,
  bytes,
  percentage: totalBytes ? (bytes / totalBytes) * 100 : 0,
}));

let offset = 0;
const segments = visible.map(({ language, percentage }) => {
  const width = 636 * (percentage / 100);
  const segment = `<rect x="${22 + offset}" y="58" width="${width.toFixed(2)}" height="18" fill="${colors[language] || "#8b949e"}"/>`;
  offset += width;
  return segment;
}).join("");

const legend = visible.map(({ language, percentage }, index) => {
  const column = index % 2;
  const row = Math.floor(index / 2);
  const x = 30 + column * 320;
  const y = 116 + row * 34;
  const color = colors[language] || "#8b949e";
  return `<circle cx="${x}" cy="${y - 5}" r="6" fill="${color}"/><text x="${x + 16}" y="${y}" class="legend">${escapeXml(language)} ${percentage.toFixed(1)}%</text>`;
}).join("");

const emptyState = '<text x="340" y="130" text-anchor="middle" class="empty">No public language data yet</text>';

const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="680" height="260" viewBox="0 0 680 260" role="img" aria-labelledby="title desc">
  <title id="title">Most used languages</title>
  <desc id="desc">Languages aggregated from ${escapeXml(username)} public, non-fork repositories.</desc>
  <style>
    .title { fill: #e6edf3; font: 700 24px "Comic Sans MS", "Comic Sans", cursive; }
    .legend { fill: #c9d1d9; font: 16px "Comic Sans MS", "Comic Sans", cursive; }
    .empty { fill: #8b949e; font: 17px "Comic Sans MS", "Comic Sans", cursive; }
  </style>
  <rect width="680" height="260" rx="8" fill="#0d1117"/>
  <text x="22" y="37" class="title">LANGUAGE MATRIX</text>
  <clipPath id="bar"><rect x="22" y="58" width="636" height="18" rx="9"/></clipPath>
  <g clip-path="url(#bar)">${visible.length ? segments : ""}</g>
  <g>${visible.length ? legend : emptyState}</g>
</svg>`;

await mkdir("assets", { recursive: true });
await writeFile("assets/languages.svg", svg);
console.log(`Generated language stats from ${ownedRepositories.length} public repositories.`);
