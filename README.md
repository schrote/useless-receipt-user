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
