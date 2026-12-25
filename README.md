# atf-warmup
ATF Team Warmup – Collaborative To-Do List Web Application.

## Running the app locally

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Git

You don't need to create a virtual environment yourself, because uv handles that.

### Setup

1. Clone the repository and go into the project folder:

   ```bash
   git clone <repository-url>
   cd <project-folder>
   ```

2. Install the dependencies:

   ```bash
   uv sync
   ```

3. Apply the database migrations:

   ```bash
   uv run python manage.py migrate
   ```

4. Start the development server:

   ```bash
   uv run python manage.py runserver
   ```

5. Open http://127.0.0.1:8000/ in your browser.

### Admin access (optional)

To use the Django admin at http://127.0.0.1:8000/admin/, create a superuser:

```bash
uv run python manage.py createsuperuser
```

### Common tasks

| Task | Command |
| --- | --- |
| Add a dependency | `uv add <package>` |
| Create migrations after changing models | `uv run python manage.py makemigrations` |
| Run tests | `uv run python manage.py test` |

After pulling new changes, run `uv sync` and `uv run python manage.py migrate` again.