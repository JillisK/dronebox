#!/bin/bash
# Keeps the HAT's 4G data connection up for the drone box.
#
# Strict on purpose: this adds NO general internet route over 4G, so nothing on
# the Pi can use the SIM's data bundle by itself. Only a program that ties its
# connection to wwan0 (the box's sender) goes over 4G. Two small exceptions:
#   - the SIM's own DNS servers get a route over 4G, so the server's name can
#     be looked up without wifi, and that address is written to /etc/hosts;
#   - with ALLOW_TAILSCALE=yes, Tailscale may use 4G, but only when there is no
#     other route (no wifi), so the Pi stays reachable over SSH in the field.
#
# Settings: /etc/dronebox-4g.env (see 4g.env.example). Runs as root via
# dronebox-4g.service. Log: journalctl -u dronebox-4g

set -u

ENV_FILE=/etc/dronebox-4g.env
# shellcheck source=/dev/null
[ -r "$ENV_FILE" ] && . "$ENV_FILE"

APN=${APN:-internet}
DEVICE=${DEVICE:-/dev/cdc-wdm0}
IFACE=${IFACE:-wwan0}
SERVER_HOST=${SERVER_HOST:-}
ALLOW_TAILSCALE=${ALLOW_TAILSCALE:-no}
CHECK_SECONDS=${CHECK_SECONDS:-30}
HOSTS_REFRESH_SECONDS=${HOSTS_REFRESH_SECONDS:-600}

TABLE=4044          # routing table only Tailscale may use (ALLOW_TAILSCALE=yes)
RULE_PRIORITY=5240  # sits between Tailscale's own rules: only used without wifi
TAILSCALE_MARK=0x80000/0xff0000
HOSTS_BEGIN="# dronebox-4g begin"
HOSTS_END="# dronebox-4g end"

handle=""         # packet data handle of the session this script started
cid=""            # QMI client id that belongs to that session
current_addr=""   # 4G address now on the interface
dns_servers=""    # the SIM's DNS servers, routed over 4G
next_hosts_refresh=0

log() { echo "$*"; }  # the journal stores stdout

qmi() { qmicli -p -d "$DEVICE" "$@"; }

is_connected() {
  qmi --wds-get-packet-service-status 2>/dev/null | grep -q "Connection status: 'connected'"
}

start_session() {
  ip link set "$IFACE" down
  echo Y > "/sys/class/net/$IFACE/qmi/raw_ip"
  ip link set "$IFACE" up

  local out
  out=$(qmi --device-open-net='net-raw-ip|net-no-qos-header' \
            --wds-start-network="apn='$APN',ip-type=4" \
            --client-no-release-cid 2>&1)
  handle=$(sed -n "s/.*Packet data handle: '\([0-9]*\)'.*/\1/p" <<<"$out")
  cid=$(sed -n "s/.*CID: '\([0-9]*\)'.*/\1/p" <<<"$out")

  if [ -n "$handle" ]; then
    log "4G session started"
    return 0
  fi
  # No new session: give the client id back, so they don't pile up in the HAT.
  [ -n "$cid" ] && qmi --client-cid="$cid" --wds-noop >/dev/null 2>&1
  cid=""
  if is_connected; then
    log "4G session was already running"
    return 0
  fi
  log "could not start 4G: $(tr '\n' ' ' <<<"$out")"
  return 1
}

# Puts the address and the small DNS routes on wwan0. Safe to run again.
configure() {
  local settings addr dns1 dns2 d
  settings=$(qmi --wds-get-current-settings 2>&1) || {
    log "could not read 4G settings: $(tr '\n' ' ' <<<"$settings")"
    return 1
  }
  addr=$(sed -n "s/.*IPv4 address: \([0-9.]*\).*/\1/p" <<<"$settings")
  dns1=$(sed -n "s/.*IPv4 primary DNS: \([0-9.]*\).*/\1/p" <<<"$settings")
  dns2=$(sed -n "s/.*IPv4 secondary DNS: \([0-9.]*\).*/\1/p" <<<"$settings")
  if [ -z "$addr" ]; then
    log "4G settings have no IPv4 address"
    return 1
  fi
  [ "$addr" = "$current_addr" ] && [ -n "$(ip -4 -o addr show dev "$IFACE")" ] && return 0

  remove_dns_routes
  ip -4 addr flush dev "$IFACE"
  ip addr add "$addr/32" dev "$IFACE"
  dns_servers="$dns1 $dns2"
  for d in $dns_servers; do
    ip route replace "$d/32" dev "$IFACE"
  done

  if [ "$ALLOW_TAILSCALE" = yes ]; then
    ip route replace default dev "$IFACE" table "$TABLE"
    if ! ip rule show | grep -q "^$RULE_PRIORITY:"; then
      ip rule add priority "$RULE_PRIORITY" fwmark "$TAILSCALE_MARK" lookup "$TABLE"
    fi
  fi

  current_addr=$addr
  next_hosts_refresh=0
  log "4G ready: address $addr, DNS $dns_servers, Tailscale over 4G: $ALLOW_TAILSCALE"
}

remove_dns_routes() {
  local d
  for d in $dns_servers; do
    ip route del "$d/32" dev "$IFACE" 2>/dev/null
  done
  dns_servers=""
}

# Writes "<address> <name>" between our two marker lines in /etc/hosts,
# or removes the block when called without an argument.
set_hosts_entry() {
  local tmp
  tmp=$(mktemp) || return 1
  sed "/^$HOSTS_BEGIN\$/,/^$HOSTS_END\$/d" /etc/hosts > "$tmp"
  if [ -n "${1:-}" ]; then
    printf '%s\n%s\n%s\n' "$HOSTS_BEGIN" "$1" "$HOSTS_END" >> "$tmp"
  fi
  if ! cmp -s "$tmp" /etc/hosts; then
    cat "$tmp" > /etc/hosts
  fi
  rm -f "$tmp"
}

# Looks up the server's address at the SIM's DNS servers, over 4G, and keeps it
# in /etc/hosts. Without wifi the Pi's normal DNS can't be reached, this can.
refresh_server_address() {
  [ -n "$SERVER_HOST" ] || return 0
  local d found=""
  for d in $dns_servers; do
    found=$(timeout 10 busybox nslookup -type=a "$SERVER_HOST" "$d" 2>/dev/null |
      awk '/^Name:/ {named=1} named && /^Address/ {print $NF}' |
      grep -E '^[0-9]+(\.[0-9]+){3}$' | head -1)
    [ -n "$found" ] && break
  done
  if [ -n "$found" ]; then
    set_hosts_entry "$found $SERVER_HOST"
  else
    log "could not look up $SERVER_HOST over 4G, keeping the last known address"
  fi
}

cleanup() {
  log "stopping: removing the 4G address and routes"
  set_hosts_entry ""
  ip rule del priority "$RULE_PRIORITY" 2>/dev/null
  ip route flush table "$TABLE" 2>/dev/null
  remove_dns_routes
  ip -4 addr flush dev "$IFACE" 2>/dev/null
  if [ -n "$handle" ] && [ -n "$cid" ]; then
    qmi --wds-stop-network="$handle" --client-cid="$cid" >/dev/null 2>&1
  fi
}
trap 'cleanup; exit 0' TERM INT

log "starting: APN $APN on $DEVICE / $IFACE, Tailscale over 4G: $ALLOW_TAILSCALE"
while true; do
  if [ ! -e "$DEVICE" ] || [ ! -e "/sys/class/net/$IFACE" ]; then
    # HAT missing or restarting: forget the old session, wait for it to return.
    [ -n "$current_addr" ] && log "HAT not found, waiting for it"
    handle="" cid="" current_addr=""
  elif ! is_connected; then
    [ -n "$current_addr" ] && log "4G connection lost, reconnecting"
    current_addr=""
    start_session && configure
  else
    configure
  fi

  if [ -n "$current_addr" ] && [ "$SECONDS" -ge "$next_hosts_refresh" ]; then
    refresh_server_address
    next_hosts_refresh=$((SECONDS + HOSTS_REFRESH_SECONDS))
  fi

  sleep "$CHECK_SECONDS" &
  wait $!
done
