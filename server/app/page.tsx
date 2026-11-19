import { connection } from "next/server";
import { Suspense } from "react";
import { ensureTable } from "@/lib/db";
import { hideBox, showBox } from "./actions";
import { AutoRefresh } from "./components/AutoRefresh";
import { LastUpdate } from "./components/LastUpdate";
import { Masthead } from "./components/Masthead";
import { logOut } from "./login/actions";

const LOG_LIMIT = 100;
const TIME_ZONE = "Europe/Amsterdam";
const CAN_HIDE_AFTER_SECONDS = 30; // a box that is still sending can't be hidden
const AUTO_HIDE_AFTER_HOURS = 2; // a box silent this long leaves the strips by itself

// Sensor field names the box sends. Placeholders until the sensors are chosen:
// change them here. The page finds them at the top level of a message, or one
// level down, for example inside "sensors": {...}.
const SENSOR_FIELDS = {
  temperature: "temperature_c",
  humidity: "humidity_percent",
  battery: "battery_percent",
  shock: "shock_detected",
};

// GPS accuracy is estimated from HDOP: about 4.5 m per HDOP point, from the HAT
// test on 9 Nov (HDOP 0.9 with about 4 m error). If the box ever sends its own
// estimate as position.horizontal_error_m, that is used instead.
const METRES_PER_HDOP = 4.5;

type Position = {
  fix?: string;
  lat?: number;
  lon?: number;
  position_time?: string;
  altitude_m?: number;
  speed_mps?: number;
  course?: number | null;
  satellites?: number;
  hdop?: number | null;
  pdop?: number | null;
  vdop?: number | null;
  horizontal_error_m?: number | null;
};

type Message = {
  info?: { box_id?: string; time?: string; msg_id?: string };
  position?: Position | null;
  [key: string]: unknown;
};

type Row = {
  id: string;
  box_id: string;
  box_time: string | Date | null;
  received_at: string | Date;
  data: Message;
};

// Position columns in the message log. Anything else in a message
// (sensors, later) gets its own column automatically.
const POSITION_COLUMNS: { key: keyof Position; label: string; digits: number }[] = [
  { key: "lat", label: "Latitude", digits: 5 },
  { key: "lon", label: "Longitude", digits: 5 },
  { key: "altitude_m", label: "Altitude (m)", digits: 1 },
  { key: "speed_mps", label: "Speed (m/s)", digits: 2 },
  { key: "course", label: "Course (°)", digits: 0 },
  { key: "satellites", label: "Satellites", digits: 0 },
  { key: "hdop", label: "HDOP", digits: 1 },
  { key: "pdop", label: "PDOP", digits: 1 },
  { key: "vdop", label: "VDOP", digits: 1 },
];

const clockFormat = new Intl.DateTimeFormat("en-GB", {
  timeZone: TIME_ZONE,
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});
const dayFormat = new Intl.DateTimeFormat("en-GB", {
  timeZone: TIME_ZONE,
  day: "numeric",
  month: "short",
});

export default function Home() {
  return (
    <>
      <Masthead />

      <main className="page">
        <form action={logOut} className="page-actions">
          <button type="submit" className="button button-small">
            Log out
          </button>
        </form>

        <div className="intro">
          <h1>Drone sample box</h1>
          <p>Where the box is right now, and every message it has sent. The box reports every 10 seconds.</p>
        </div>

        <Suspense fallback={<p className="loading">Loading the latest messages…</p>}>
          <Dashboard />
        </Suspense>

        <p className="footnote">
          Times are Dutch time. This page refreshes every 5 seconds while it is open.
          <br />
          This web page was built with Claude.
        </p>
      </main>

      <AutoRefresh seconds={5} />
    </>
  );
}

async function loadReadings() {
  const sql = await ensureTable();
  const [log, latest, count, hidden] = await Promise.all([
    sql`
      SELECT id, box_id, box_time, received_at, data FROM readings
      ORDER BY box_time DESC NULLS LAST, received_at DESC
      LIMIT ${LOG_LIMIT}`,
    sql`
      SELECT DISTINCT ON (box_id) id, box_id, box_time, received_at, data FROM readings
      ORDER BY box_id, received_at DESC`,
    sql`SELECT count(*)::int AS total FROM readings`,
    sql`SELECT box_id, hidden_at, state FROM hidden_boxes`,
  ]);
  const boxes = (latest as Row[]).sort(
    (a, b) => new Date(b.received_at).getTime() - new Date(a.received_at).getTime(),
  );

  // What someone chose for each box with Hide or Show, and when.
  const choices = new Map(
    (hidden as { box_id: string; hidden_at: string | Date; state: string }[]).map((h) => [
      h.box_id,
      { state: h.state, at: new Date(h.hidden_at).getTime() },
    ]),
  );

  const checkedAt = Date.now();
  const isHidden = (row: Row) => {
    const choice = choices.get(row.box_id);
    const lastMessage = new Date(row.received_at).getTime();
    // Shown by hand: stays on the board until someone hides it again.
    if (choice?.state === "shown") return false;
    // Hidden by hand: stays hidden until the box sends a new message.
    if (choice?.state === "hidden" && lastMessage <= choice.at) return true;
    // Otherwise: hidden by itself after 2 hours of silence, back as soon as it sends.
    return checkedAt - lastMessage > AUTO_HIDE_AFTER_HOURS * 60 * 60 * 1000;
  };

  return {
    log: log as Row[],
    shownBoxes: boxes.filter((row) => !isHidden(row)),
    hiddenBoxes: boxes.filter(isHidden),
    total: Number(count[0]?.total ?? 0),
    checkedAt,
  };
}

async function Dashboard() {
  await connection(); // always read fresh data, never a cached copy

  const data = await loadReadings().catch((error: unknown) => {
    console.error("Could not read the readings:", error);
    return null;
  });

  if (!data) {
    return (
      <div className="notice" role="alert">
        <p className="notice-title">The database can’t be reached.</p>
        <p>Check that DATABASE_URL is set for this project, then reload the page.</p>
      </div>
    );
  }

  if (data.log.length === 0) {
    return (
      <div className="notice">
        <p className="notice-title">No messages yet.</p>
        <p>Start the box. Its first message appears here within about 15 seconds.</p>
      </div>
    );
  }

  const today = dayFormat.format(new Date());
  const extraKeys = collectExtraKeys(data.log);

  return (
    <>
      {data.shownBoxes.length > 0 && (
        <section className="board" aria-label="Boxes">
          {data.shownBoxes.map((row) => (
            <BoxStrip
              key={row.box_id}
              row={row}
              today={today}
              canHide={
                data.checkedAt - new Date(row.received_at).getTime() >
                CAN_HIDE_AFTER_SECONDS * 1000
              }
            />
          ))}
        </section>
      )}

      {data.hiddenBoxes.length > 0 && (
        <div className="hidden-boxes">
          <span>Hidden:</span>
          {data.hiddenBoxes.map((row) => (
            <form key={row.box_id} action={showBox.bind(null, row.box_id)} className="hidden-box">
              <span className="hidden-box-id">{row.box_id}</span>
              <button type="submit" className="text-button">
                Show
              </button>
            </form>
          ))}
        </div>
      )}
      <section className="log" aria-labelledby="log-title">
        <div className="log-head">
          <h2 id="log-title">Message log</h2>
          <p className="log-count">
            {data.total > data.log.length
              ? `Newest ${data.log.length} of ${data.total.toLocaleString("en-GB")} messages`
              : `${data.total} ${data.total === 1 ? "message" : "messages"}`}
          </p>
        </div>

        <div className="table-wrap" tabIndex={0} aria-label="Message log, scrollable">
          <table>
            <thead>
              <tr>
                <th scope="col">Time</th>
                <th scope="col">Box</th>
                <th scope="col">Fix</th>
                {POSITION_COLUMNS.map((column) => (
                  <th key={column.key} scope="col" className="num">
                    {column.label}
                  </th>
                ))}
                {extraKeys.map((key) => (
                  <th key={key} scope="col">
                    {key}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.log.map((row) => {
                const position = row.data.position ?? null;
                const extras = flattenExtras(row.data);
                return (
                  <tr key={row.id} data-fix={position?.fix ?? "none"}>
                    <td className="time">{formatTime(row.box_time ?? row.received_at, today)}</td>
                    <td>{row.box_id}</td>
                    <td>{fixLabel(position?.fix, true)}</td>
                    {POSITION_COLUMNS.map((column) => (
                      <td key={column.key} className="num pos">
                        {formatNumber(position?.[column.key], column.digits)}
                      </td>
                    ))}
                    {extraKeys.map((key) => (
                      <td key={key}>{formatValue(extras[key])}</td>
                    ))}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

// One "flight strip" per box: where it is, how the sample is doing, and how fresh
// that is. "Show all data" folds out everything else the box sent.
function BoxStrip({ row, today, canHide }: { row: Row; today: string; canHide: boolean }) {
  const position = row.data.position ?? null;
  const hasPosition = typeof position?.lat === "number" && typeof position?.lon === "number";
  const isLive = position?.fix === "2d" || position?.fix === "3d";
  const receivedAt = new Date(row.received_at).toISOString();

  const temperature = findField(row.data, SENSOR_FIELDS.temperature);
  const humidity = findField(row.data, SENSOR_FIELDS.humidity);
  const battery = findField(row.data, SENSOR_FIELDS.battery);
  const shock = findField(row.data, SENSOR_FIELDS.shock);
  const accuracy = gpsAccuracy(position);
  const otherFields = Object.entries(flattenExtras(row.data)).filter(
    ([key]) => !Object.values(SENSOR_FIELDS).some((name) => key === name || key.endsWith(`.${name}`)),
  );

  return (
    <article className="strip" aria-label={`Box ${row.box_id}`}>
      <div className="strip-status" aria-hidden="true" />

      <div className="strip-field strip-box">
        <span className="field-label">Box</span>
        <span className="strip-id">{row.box_id}</span>
        {canHide && (
          <form action={hideBox.bind(null, row.box_id)} className="hide-form">
            <button type="submit" className="text-button">
              Hide
            </button>
          </form>
        )}
      </div>

      <div className="strip-field strip-position" data-live={isLive}>
        {hasPosition && position ? (
          <>
            <span className="field-label">
              {isLive
                ? "Position"
                : `Last known position, measured ${formatTime(position.position_time, today)}`}
            </span>
            <span className="coords">
              <span>{position.lat!.toFixed(6)}</span>
              <span>{position.lon!.toFixed(6)}</span>
            </span>
            <a
              className="map-link"
              href={mapLink(position.lat!, position.lon!)}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open in Google Maps
            </a>
          </>
        ) : (
          <>
            <span className="field-label">Position</span>
            <span className="value">No position yet</span>
            <span className="sub">The box is waiting for its first GPS fix.</span>
          </>
        )}
      </div>

      <div className="strip-field strip-environment">
        <span className="field-label">Environment</span>
        <span className="value">{withUnit(temperature, 1, " °C")}</span>
        {typeof humidity === "number" && (
          <span className="sub">{Math.round(humidity)} % humidity</span>
        )}
      </div>

      <div className="strip-field strip-battery">
        <span className="field-label">Battery</span>
        <span className="value">{withUnit(battery, 0, " %")}</span>
      </div>

      <div className="strip-field strip-shock">
        <span className="field-label">Shock</span>
        <span className="value" data-alert={shock === true}>
          {shock === true ? "Shock detected" : shock === false ? "None" : "–"}
        </span>
      </div>

      <div className="strip-field strip-age">
        <span className="field-label">Last message</span>
        <LastUpdate receivedAt={receivedAt} />
        <span className="sub">at {formatTime(receivedAt, today)}</span>
      </div>

      {/* The browser folds this open and shut by itself, and keeps it open while the page refreshes. */}
      <details className="strip-more">
        <summary>
          <span className="when-closed">Show all data</span>
          <span className="when-open">Hide all data</span>
        </summary>
        <dl className="more-grid">
          <MoreItem label="GPS fix" value={fixLabel(position?.fix, false)} />
          <MoreItem label="Satellites" value={formatNumber(position?.satellites, 0)} />
          <MoreItem label="Position measured" value={formatTime(position?.position_time, today)} />
          <MoreItem label="Altitude" value={withUnit(position?.altitude_m, 1, " m")} />
          <MoreItem label="Speed" value={withUnit(position?.speed_mps, 1, " m/s")} />
          <MoreItem label="Course" value={withUnit(position?.course, 0, "°")} />
          <MoreItem label="GPS accuracy" value={accuracy.text} note={accuracy.note} />
          {otherFields.map(([key, value]) => (
            <MoreItem key={key} label={key} value={formatValue(value)} />
          ))}
        </dl>
      </details>
    </article>
  );
}

function MoreItem({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="more-item">
      <dt>{label}</dt>
      <dd>
        {value}
        {note && <span className="sub">{note}</span>}
      </dd>
    </div>
  );
}

// Finds a field by name at the top level of a message or one level down.
function findField(message: Message, name: string): unknown {
  const fields = flattenExtras(message);
  if (name in fields) return fields[name];
  const nested = Object.keys(fields).find((key) => key.endsWith(`.${name}`));
  return nested === undefined ? undefined : fields[nested];
}

// "< 5 m": the GPS's own estimate if the box sends one, otherwise estimated from HDOP.
function gpsAccuracy(position: Position | null): { text: string; note?: string } {
  const measured = position?.horizontal_error_m;
  if (typeof measured === "number") {
    return { text: accuracyBand(measured), note: `GPS estimate: ${measured.toFixed(1)} m` };
  }
  const hdop = position?.hdop;
  if (typeof hdop !== "number") return { text: "–" };
  return { text: accuracyBand(hdop * METRES_PER_HDOP), note: `estimated from HDOP ${hdop.toFixed(1)}` };
}

function accuracyBand(metres: number): string {
  for (const limit of [3, 5, 10, 20]) {
    if (metres <= limit) return `< ${limit} m`;
  }
  return "> 20 m";
}

function withUnit(value: unknown, digits: number, unit: string): string {
  return typeof value === "number" ? `${value.toFixed(digits)}${unit}` : "–";
}

function mapLink(lat: number, lon: number): string {
  return `https://www.google.com/maps/search/?api=1&query=${lat},${lon}`;
}

function fixLabel(fix: string | undefined, short: boolean): string {
  if (fix === "3d") return short ? "3D" : "3D fix";
  if (fix === "2d") return short ? "2D" : "2D fix";
  return "No fix";
}

function formatTime(value: string | Date | null | undefined, today: string): string {
  if (!value) return "–";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "–";
  const day = dayFormat.format(date);
  const clock = clockFormat.format(date);
  return day === today ? clock : `${day}, ${clock}`;
}

function formatNumber(value: unknown, digits: number): string {
  return typeof value === "number" ? value.toFixed(digits) : "–";
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "–";
  if (typeof value === "boolean") return value ? "yes" : "no";
  if (typeof value === "number" || typeof value === "string") return String(value);
  return JSON.stringify(value);
}

// Everything in a message besides info and position, one level deep:
// {"temperature": 4.2} → "temperature", {"sensors": {"humidity": 60}} → "sensors.humidity".
function flattenExtras(message: Message): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(message)) {
    if (key === "info" || key === "position") continue;
    if (value && typeof value === "object" && !Array.isArray(value)) {
      for (const [subKey, subValue] of Object.entries(value)) {
        out[`${key}.${subKey}`] = subValue;
      }
    } else {
      out[key] = value;
    }
  }
  return out;
}

function collectExtraKeys(rows: Row[]): string[] {
  const keys = new Set<string>();
  for (const row of rows) {
    for (const key of Object.keys(flattenExtras(row.data))) keys.add(key);
  }
  return [...keys];
}
