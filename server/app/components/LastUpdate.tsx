"use client";

import { useSyncExternalStore } from "react";

const STALE_AFTER_SECONDS = 30;

// A clock that ticks once a second. On the server there is no clock (null),
// so the first render shows a placeholder and the browser fills in the age.
function subscribe(onTick: () => void) {
  const timer = setInterval(onTick, 1000);
  return () => clearInterval(timer);
}
const nowInSeconds = () => Math.floor(Date.now() / 1000);
const noClockOnServer = () => null;

// "8 s ago", turning red once no message has arrived for 30 seconds.
export function LastUpdate({ receivedAt }: { receivedAt: string }) {
  const now = useSyncExternalStore(subscribe, nowInSeconds, noClockOnServer);

  if (now === null) {
    return <span className="age">&nbsp;</span>;
  }

  const seconds = Math.max(0, now - Math.floor(Date.parse(receivedAt) / 1000));
  const stale = seconds > STALE_AFTER_SECONDS;
  return (
    <span className="age" data-stale={stale}>
      {formatAge(seconds)}
    </span>
  );
}

function formatAge(seconds: number): string {
  if (seconds < 60) return `${seconds} s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return `${hours} h ago`;
  return `${Math.floor(hours / 24)} days ago`;
}
