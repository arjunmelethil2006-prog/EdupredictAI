# Vercel deployment
Import the GitHub repository in Vercel, then select vercel-deploy as the production branch. Use the Django framework preset (native Django support), Python 3.12, and the repository root. Keep the Hobby plan for a personal, noncommercial college demo within plan limits.

Configure these secrets in the Production environment only:
- DATABASE_URL: existing Neon edupredict database URI (postgresql://..., TLS enabled); paste only the URI, not a psql shell command.
- DJANGO_SECRET_KEY: a fresh unique random secret.
- DJANGO_SUPERUSER_USERNAME: edupredict_admin, or another unique username.
- DJANGO_SUPERUSER_PASSWORD: a strong password of your choice for initial admin creation.
- DB_ENGINE: postgres.
- DJANGO_DEBUG: 0.

Do not commit secrets. Do not deploy previews against the production database. For an isolated preview database, set its own environment values and ALLOW_ISOLATED_PREVIEW_DB=1.

The build script trains a synthetic-data model, creates migration files, applies migrations, initializes the first admin, and collects static files. Native Django routing serves the full application on Vercel Functions, without Docker or Gunicorn. Verify that the build includes the generated model and metrics files and fits the Python function size limit. Remove the initial admin password from build secrets after the administrator exists.

The Vercel branch excludes mysqlclient (a native dependency). Local MySQL and Render support remain on main. Vercel live testing is still required. Keep Render running unchanged until Vercel is verified; use separate database branches for test deployments.
