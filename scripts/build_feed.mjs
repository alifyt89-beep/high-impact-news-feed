import fs from "node:fs/promises";
import path from "node:path";

const OUTPUT_PATH = path.resolve("data/high-impact.json");
const FEED_URL = process.env.CALENDAR_FEED_URL || "";

function toIsoUtc(rawDate) {
  if (!rawDate) return null;
  const parsed = new Date(rawDate);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toISOString();
}

function normalizeEvents(payload) {
  const list = Array.isArray(payload)
    ? payload
    : Array.isArray(payload?.events)
      ? payload.events
      : [];

  const dedup = new Map();

  for (const item of list) {
    const impact = String(item?.impact ?? "").trim().toLowerCase();
    if (impact !== "high") continue;

    const currency = String(item?.currency ?? item?.country ?? "").trim().toUpperCase();
    const title = String(item?.title ?? item?.event ?? "").trim();
    const timeUtc = toIsoUtc(item?.timeUtc ?? item?.date ?? item?.timestamp);

    if (!currency || !title || !timeUtc) continue;

    const key = `${timeUtc}|${currency}|${title}`;
    dedup.set(key, {
      timeUtc,
      currency,
      title,
      impact: "High"
    });
  }

  return [...dedup.values()].sort((a, b) => a.timeUtc.localeCompare(b.timeUtc));
}

async function readExistingEvents() {
  try {
    const raw = await fs.readFile(OUTPUT_PATH, "utf8");
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

async function main() {
  await fs.mkdir(path.dirname(OUTPUT_PATH), { recursive: true });
  const existing = await readExistingEvents();

  if (!FEED_URL) {
    console.log("CALENDAR_FEED_URL belum diatur; mempertahankan data/high-impact.json yang ada.");
    if (existing.length === 0) {
      await fs.writeFile(OUTPUT_PATH, "[]\n", "utf8");
    }
    return;
  }

  const response = await fetch(FEED_URL, {
    headers: {
      "User-Agent": "HighImpactNewsGuard-FeedBuilder/1.0",
      "Accept": "application/json"
    }
  });

  if (!response.ok) {
    console.warn(`Fetch gagal (HTTP ${response.status}); mempertahankan data lama.`);
    return;
  }

  const json = await response.json();
  const events = normalizeEvents(json);

  if (events.length === 0 && existing.length > 0) {
    console.warn("Hasil filter kosong; mempertahankan data lama sebagai fallback.");
    return;
  }

  await fs.writeFile(OUTPUT_PATH, `${JSON.stringify(events, null, 2)}\n`, "utf8");
  console.log(`Tersimpan ${events.length} event High Impact ke data/high-impact.json.`);
}

main().catch((err) => {
  console.error("Error:", err);
  process.exit(1);
});
