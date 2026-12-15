# EdupredictAI
Smart learning. Early insights.

Django/MySQL student attendance and academic risk monitoring for Admin, Teacher, Student and Parent. Risk categories are At Risk, Needs Attention and Not at Risk, not pass/fail.

## Setup (Python 3.12)
Create a virtual environment, install requirements, copy .env.example to .env, and create a MySQL database and user. For a local SQLite demonstration set DB_ENGINE=sqlite. Never commit actual credentials.

    pip install -r requirements.txt
    python -m ml.generate
    python -m ml.train
    python manage.py makemigrations core
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Open http://127.0.0.1:8000/. Admin creates classrooms and approves teachers; teachers approve students and parents in their classroom. Parents must be linked to a registered student and verified by the teacher. Teachers enter cumulative attendance and marks and write support notes. For fictional demo accounts, set DEMO_PASSWORD to a unique password of at least 10 characters and run python manage.py seed_demo.

The public repository uses newly generated synthetic data; to use the original 1000-row CSV supplied in the project ZIP, run python -m ml.train --csv PATH. Model scores are not calibrated probabilities or validated real-world predictions. Forecast assumes current attendance rate continues; best case assumes all remaining classes attended. Condonation thresholds are illustrative and configurable, not official eligibility decisions. Review privacy and access controls before using real records.

## Deployment
Set DJANGO_DEBUG=0, DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS and DB credentials via environment variables. Use a WSGI server, HTTPS and persistent MySQL. Run migrations and collectstatic. No hosting service or production database has been provisioned. GitHub Actions checks SQLite and tests; MySQL integration still needs verification.
