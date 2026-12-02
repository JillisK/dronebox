# 4G service

Keeps the SIM7600 HAT's 4G data connection up, and makes sure only the box's
sender uses it.

## What it does

- Connects to 4G at boot with the APN from the settings, and reconnects when
  the connection drops or the HAT restarts.
- Adds **no** general internet route over 4G. Everything else on the Pi (other
  programs, updates, a VPN) keeps using wifi, or has no internet without wifi.
  Only a program that ties its connection to `wwan0` goes over 4G.
- Routes only the SIM's own DNS servers over 4G, looks up the server's address
  there, and keeps it in `/etc/hosts`, so the sender can find the server
  without wifi.
- With `ALLOW_TAILSCALE=yes`: Tailscale may use 4G when there is no wifi, so
  you can still SSH into the Pi in the field.

The sender needs `"network_interface": "wwan0"` in `config.json` to use 4G.

## Install

Needs `libqmi-utils` (for `qmicli`). `busybox` is already on Raspberry Pi OS.

```
sudo apt install libqmi-utils
sudo install -m 755 system/4g/dronebox-4g.sh /usr/local/sbin/dronebox-4g
sudo install -m 644 system/4g/dronebox-4g.service /etc/systemd/system/
sudo cp system/4g/4g.env.example /etc/dronebox-4g.env
sudo nano /etc/dronebox-4g.env
sudo systemctl daemon-reload
sudo systemctl enable --now dronebox-4g
```

In `/etc/dronebox-4g.env`, set `ALLOW_TAILSCALE=yes` on the Pi in the box, and
`no` on a Pi that also does other things.

## Check

```
systemctl status dronebox-4g
journalctl -u dronebox-4g -f
ip -br addr show wwan0
ip route show default
```

`wwan0` should have an address, and `ip route show default` should only show
wifi (or nothing, without wifi): 4G is never the default route.

## Update after a git pull

```
sudo install -m 755 system/4g/dronebox-4g.sh /usr/local/sbin/dronebox-4g
sudo systemctl restart dronebox-4g
```

## Remove

```
sudo systemctl disable --now dronebox-4g
sudo rm /usr/local/sbin/dronebox-4g /etc/systemd/system/dronebox-4g.service /etc/dronebox-4g.env
sudo systemctl daemon-reload
```
