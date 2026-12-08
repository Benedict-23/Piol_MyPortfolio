JHON BENEDICT PIOL - PORTFOLIO (FLASK VERSION)
==============================================

RUN IT (Windows / VS Code terminal)
  1.  cd into this folder
  2.  python -m venv .venv            (optional, recommended)
      .venv\Scripts\activate
  3.  pip install -r requirements.txt
  4.  python app.py

  The terminal shows your links and a QR code. Scan the QR with your phone
  (phone and computer must be on the same Wi-Fi). If the phone can't open it,
  allow Python through Windows Firewall (Private networks).

ADMIN PAGE  (only you can edit)
  Add  /admin  to the end of your site address, e.g.
      http://127.0.0.1:5000/admin
  First run: the terminal prints a one-time admin password (username: admin).
  Change it inside Admin > Account, or run:  python app.py --set-password
  Everyone else only sees the normal read-only website. Nothing on the public
  pages links to /admin, and every edit request needs your login.

  In the admin you can edit every text, skill bar, project, picture, link and
  achievement, reorder items, upload your photo, and read messages sent from the
  Contact form. Press "Save changes" (or Ctrl+S) - the site updates instantly,
  no restart needed.

HOW IT'S BUILT
  app.py              Flask server, admin login, saving, uploads, QR code
  templates/          the 5 pages (Jinja) + admin pages
  static/css/         style.css (site) and admin.css
  static/js/          site.js (menu + skill bars), admin.js (admin editor)
  static/images/      default photo        static/uploads/   photos you upload
  data/site.json      your live content (created on first run)
  data/site.default.json  original content (never changed)
  data/messages.json  contact-form inbox     data/admin.json  hashed password

OPTIONS
  python app.py --port 8000          use another port
  python app.py --host 127.0.0.1     this computer only (no QR for phones)

PUTTING IT ONLINE
  GitHub Pages can't run Flask (it only hosts static files). Use a Python host
  such as PythonAnywhere or Render. Set the environment variables ADMIN_PASSWORD
  (and optionally ADMIN_USERNAME, SECRET_KEY), and use a host that keeps the
  data/ and static/uploads/ folders between restarts. Run with a production
  server, e.g.  pip install waitress  then  waitress-serve --port=8000 app:app
