# Receipt Task Printer

A tiny local webservice + webpage for printing tasks to a receipt printer.

## Setup

1. Open a terminal in this folder.
2. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

3. Run the server:

   ```
   python app.py
   ```

4. Open your browser to:

   ```
   http://localhost:5000
   ```

5. Pick your receipt printer from the dropdown (it lists whatever shows up
   in your Windows "Printers & scanners" settings), type a task, and hit
   **Print Task**.

## Setting up passwords and limits

Each person gets their own password and their own daily print limit,
defined in `users.json`. **This file holds real passwords and is
gitignored on purpose - it should never end up in your GitHub repo.**

To set it up:

```
cp users.example.json users.json
```

Then edit `users.json` and fill in real names, passwords, and limits:

```json
{
  "name": "guest1",
  "password": "pick-a-real-password-here",
  "daily_limit": 10
}
```

Add or remove entries as needed - just keep it valid JSON. Changes take
effect the next time someone logs in, no restart needed. If `users.json`
doesn't exist yet (e.g. right after cloning from GitHub), the app will
tell you to create it instead of starting.

When you run `python app.py`, the server prints out the current list of
names/passwords/limits in the terminal so you have them handy to share.

Each person's usage resets at midnight and is tracked in `usage.json`
(created automatically, also gitignored). If someone hits their limit,
they'll see a message telling them to try again tomorrow.

## Publishing this on GitHub

The included `.gitignore` already excludes:
- `users.json` - your real passwords
- `usage.json` - your local print history/counts

`users.example.json` (placeholder values only) is safe to commit and
serves as the template for anyone who clones the repo, including future
you on a different computer.

Nothing else in this project - the code, README, or config - contains
anything specific to your machine (no hostnames, local IPs, file paths,
or device identifiers), so it's fine to make the repo public. The only
things that matter for security are keeping `users.json` out of git and
not posting your Tailscale Funnel URL somewhere public along with a
guessable password.

## Accessing it from outside your home (sharing with others)

To let people print from anywhere (not just your WiFi), you need a public
address that points at your PC. Two good free options that don't require
opening ports on your router:

**Tailscale Funnel** (easiest)
1. Install Tailscale (https://tailscale.com/download) and sign in.
2. With `app.py` running, open a terminal and run:
   ```
   tailscale funnel 5000
   ```
3. Tailscale gives you a public HTTPS URL like
   `https://your-machine.your-tailnet.ts.net` - share that link. It stays
   private/off until you run this command, and you can stop it any time
   with `tailscale funnel off`.

**Cloudflare Tunnel** (more setup, lets you use your own domain)
1. Install `cloudflared` (https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/get-started/create-remote-tunnel/).
2. Run `cloudflared tunnel login`, then create a tunnel and route it to
   `http://localhost:5000` following Cloudflare's quick start guide.
3. Cloudflare gives you a public HTTPS URL to share.

Either way, **update the passwords in `users.json` first** (see above) -
once there's a public link, anyone who has it can reach the login page,
though they'll still need one of the passwords to actually get in.

## Accessing it from your phone (or other devices on WiFi)

1. Find your PC's local IP address: open Command Prompt and run `ipconfig`.
   Look for "IPv4 Address" under your active WiFi/Ethernet adapter — it'll
   look something like `192.168.1.42`.
2. Make sure your phone is on the **same WiFi network** as your PC.
3. On your phone's browser, go to `http://192.168.1.42:5000` (using your
   actual IP from step 1).
4. If it still doesn't load, Windows Firewall is probably blocking it. Go
   to **Windows Security > Firewall & network protection > Allow an app
   through firewall**, find Python in the list (or click "Allow another
   app" and browse to your Python install) and check both Private and
   Public boxes. Alternatively, when you first run `python app.py` Windows
   may pop up a firewall prompt automatically — click "Allow access".
5. Your PC's local IP can change when it reconnects to WiFi. If it stops
   working later, just re-check it with `ipconfig`.

## Notes

- The dropdown remembers your last-picked printer in the browser, so you
  only need to select it once.
- If your receipt paper is wider than the small 58mm rolls (i.e. you're on
  an 80mm roll), open `app.py` and change `CHARS_PER_LINE = 32` to `48` so
  the divider lines match your paper width.
- If printing fails with a permissions or "access denied" error, try
  running your terminal as Administrator once — some receipt printer
  drivers restrict raw access otherwise.
- If the printer dropdown is empty, double check the printer shows up
  under Windows Settings > Bluetooth & devices > Printers & scanners.

## What's next

This is intentionally basic — just one task at a time, no history or
queue. Good next steps once this is working: a queue of tasks with a
"print all" button, saved task templates, QR codes on the receipt, or a
small SQLite log of everything you've printed.
