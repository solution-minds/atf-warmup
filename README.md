# atf-warmup

A to-do list web app for planning your day.

## What was built

- Sign up, log in and log out. Each user sees only their own data.
- Lists: create, rename and delete, with a default Inbox.
- Items: add, edit, delete, mark done or not done, and add notes.
- Optional due date, start time and duration, with overdue highlighting.
- Today view grouped into Morning, Afternoon, Evening and Anytime.
- Weekday bar and date picker.
- Drag to reorder, All/Open/Done filter, clear completed and open counts.

## Stack

- **Backend:** Python 3.13, Django 6.1
- **Frontend:** Django templates, htmx, Tailwind CSS 4, SortableJS
- **Database:** SQLite
- **Tooling:** uv
- **Hosting:** not deployed yet; runs locally

## Run locally

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git.

```bash
git clone https://github.com/solution-minds/atf-warmup.git
cd atf-warmup
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Open http://127.0.0.1:8000/.

Run the tests:

```bash
uv run python manage.py test tasks core accounts.tests
```

To change styles (needs Node.js):

```bash
cd tailwindcss
npm ci
npm run build
```