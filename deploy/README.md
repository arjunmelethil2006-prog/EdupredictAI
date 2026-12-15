# Deploy EduPredict AI on Render with a free database

The default Blueprint provisions a free Docker web service in Singapore and expects an external Neon PostgreSQL database on its free plan. It does not provision a paid service. Check plan limits before deploying.

1. Create a free Neon project at https://neon.com and a database, e.g. edupredict. Copy its PostgreSQL connection string (TLS enabled).
2. Connect Render to GitHub, choose New > Blueprint and select this repository. Supply the connection string as DATABASE_URL in Render's secret environment settings, not GitHub or chat. If a Blueprint already exists, add the new secret manually and set DB_ENGINE=postgres.
3. Supply a unique initial admin username and strong password in Render environment settings. The Blueprint generates Django's secret key.
4. Apply the Blueprint. Docker builds the synthetic model and static files. The container runs migrations, creates the first admin if none exists, and starts Gunicorn.
5. After successful launch, sign in at the assigned URL. Remove DJANGO_SUPERUSER_PASSWORD from hosting secrets once the initial admin exists. Create classrooms and approve teachers.
6. Export backups regularly and review free-tier limits. No real student data should be used without institutional authorization and privacy safeguards.

MySQL remains available for local development or a separate MySQL server. For MySQL cloud deployment, manually set DB_ENGINE=mysql and DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_PORT, and provider-required TLS settings. Switching databases does not transfer existing data; export and migrate it separately. Free Render web services sleep after inactivity, and Render's own free Postgres expires after 30 days. Live deployment and database integration have not been verified.
