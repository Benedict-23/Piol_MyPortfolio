Jhon Benedict Piol - Portfolio

**Live website:** https://benedict-23.github.io/Piol_MyPortfolio/

## About
I am a 3rd-year BS Information Technology student at Far Eastern University, interested in web development and creating responsive, user-friendly, and visually appealing websites. My portfolio presents my work in web development and UI/UX design and my project contributions.

## Technologies Used
- Python (Flask) — serves the pages, the admin login and editor, image uploads, and the contact-form inbox
- HTML & CSS (Jinja templates) — page structure and responsive styling
- JavaScript — mobile menu, animated skill bars, and the admin editor
- VS Code — code editor
- GitHub — version control and hosting of the source code

## Featured Projects
| Project | Purpose | Tools | My contribution | Evidence |
|---|---|---|---|---|
| Hoopstart | Informational website about playing basketball and the skills needed to play it | HTML, CSS | Website pages and styling | Link coming soon |
| The Elizers Academy | Chess learning website where users can play with each other | HTML, CSS | Website pages and styling | Link coming soon |
| Campus Information App UI | Mobile interface concept for announcements, schedules and maps | Figma, UI/UX | Interface design | Link coming soon |

## Screenshot
<img width="1917" height="867" alt="image" src="https://github.com/user-attachments/assets/445df7c4-e4bc-4db5-9a01-db7a060b1720" />


## Run Locally
1. Install [Python 3](https://www.python.org/downloads/) (tick **Add python.exe to PATH** during setup), then clone or download this repository.
2. Open a terminal in the project folder (the one containing app.py) and install the dependencies:
   powershell
   python -m pip install -r requirements.txt
3. Start the site:
   powershell
   python app.py
   Open http://127.0.0.1:5000 on this computer, click the link that can be seen in the visual studio.

**Admin page:** 
Add /admin to the site address (http://127.0.0.1:5000/admin). On the first run the terminal prints a one-time admin password (username admin). Change it under Admin → Account, or run python app.py --set-password. Visitors can only view the site; only the admin can edit it.

> GitHub Pages only hosts static files, so it cannot run this Flask app. To put the site online, use a Python host such as PythonAnywhere or Render.

## Folder Structure
app.py — Flask server: pages, admin login, saving, uploads, QR code
requirements.txt — Python dependencies (Flask, qrcode)
templates/ — Jinja pages (index, about, skills, projects, contact) and the admin pages
static/css/ — style.css (website) and admin.css (admin page)
static/js/ — site.js (menu and skill bars) and admin.js (admin editor)
static/images/ — profile photo and portfolio-preview.png screenshot
static/uploads/ — pictures uploaded through the admin page
data/ — site.default.json (original content); site.json, messages.json and admin.json are created on first run and are not committed

## Credits
[Flask](https://flask.palletsprojects.com/) — web framework by the Pallets Projects
[qrcode](https://pypi.org/project/qrcode/) — Python QR code library
Fonts — Georgia and Arial system fonts

## Contact

Email: [pioljhonbenedict@gmail.com](mailto:pioljhonbenedict@gmail.com)
## Credits
[Template, icon set, image, or other resource] — [creator and source link]
[Team project, if applicable] — [team credit and my specific role]
## Contact
[GitHub profile](YOUR_GITHUB_PROFILE_URL)
[Optional professional profile](PROFILE_URL)
