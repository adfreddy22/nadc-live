# AI Give & Take — Live

## Local rehearsal (Mac)
In Terminal, enter this folder, then run:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    export ADMIN_KEY='replace-with-a-long-private-password'
    python app.py

Open http://localhost:8000/presenter and enter your password. Open the board and attendee links in separate tabs. Localhost is not accessible to attendees' phones.

## Public deployment
Deploy this folder to a Python web hosting service (for example Render) as a web service. Upload the files to a private Git repository first if required by the host. Build command: `pip install -r requirements.txt`. Start command: `gunicorn --workers 1 --threads 8 --bind 0.0.0.0:$PORT app:app`. Set ADMIN_KEY to a long private password and PUBLIC_URL to the actual HTTPS service URL. Use a persistent writable disk and set DB_PATH to a file on that disk if responses must survive restarts. Hosting costs and setup depend on provider; no hosting account is included. Do not share the admin key. Keep the service running throughout the session.

## Monday run of show
Open /presenter on your laptop and /board on the projector (full-screen browser). Show the lobby QR. Attendees scan and remain on /join. Launch questions one at a time; close voting before moving on. Approve open text responses in the presenter queue before they appear. Use the two highest priorities from question 2 to guide the demos. Launch question 5 at the end. Reset all votes before the actual session, not during it.

## Test before presenting
Use two or more phones on cellular and Wi-Fi to verify QR, vote counts, moderation, closing and advancing questions. Test projected readability and expected audience load. The app polls the shared server every 1.2 seconds. One response per browser identifier per question; this is not identity verification. No names requested. Ask participants not to enter student or staff identifying details. Open responses are grouped by exact text, not semantic similarity. Backup: use a show of hands and verbal responses if internet fails.
