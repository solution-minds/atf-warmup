# atf-warmup

A to-do list web app for planning your day.

## What was built

- Sign up, log in and log out. Each user sees only their own data.
- Create, rename and delete lists. There is a default Inbox.
- Add, edit and delete items, mark them done or not done, and add notes.
- Set an optional due date, start time and duration. Overdue items are highlighted.
- See today's items grouped into Morning, Afternoon, Evening and Anytime.
- Move between days with the weekday bar or date picker.
- Drag to reorder items, filter by All, Open or Done, clear completed items and see open counts.

## Stack and hosting

- Backend: Python 3.13, Django 6.1
- Frontend: Django templates, htmx, Tailwind CSS 4, SortableJS
- Database: SQLite
- Tooling: uv
- Hosting: Render

## Run locally

You need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/solution-minds/atf-warmup.git
cd atf-warmup
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Open http://127.0.0.1:8000/.

To run the tests:

```bash
uv run python manage.py test tasks core accounts.tests
```

To change styles (requires Node.js):

```bash
cd tailwindcss
npm ci
npm run build
```