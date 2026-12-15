# Deploy EduPredict AI on Render

The Blueprint provisions a free Docker web service in Singapore, **not** a database. A persistent MySQL server reachable from Render is required. Render-hosted MySQL is a paid private service with a paid disk; no such service is created by this blueprint. Confirm costs before provisioning. Do not use SQLite on free Render for persistent records.

1. Connect Render to GitHub, choose New > Blueprint and select this repository.
2. Supply DB_HOST, DB_NAME, DB_USER, DB_PASSWORD and DB_PORT for a MySQL database that already exists. Use a dedicated least-privilege database user that can run Django migrations. For an external MySQL server, configure provider-required TLS and set DB_SSL_CA to a CA certificate file path accessible to the container (Render secret files can be used). Restrict database network access as supported by the provider. Do not transmit real student data without secure DB transport and appropriate access controls.
3. Supply a unique initial admin username and strong password in the Render environment, not GitHub. The Blueprint generates Django's secret key automatically.
4. Apply the Blueprint. Docker builds the synthetic model, migrations and static files. The container runs migrations, creates the first admin if none exists, and starts Gunicorn.
5. After successful launch, sign in at the assigned onrender.com URL. Remove DJANGO_SUPERUSER_PASSWORD from hosting environment once the initial admin exists. Create classrooms, then approve teachers. The demo uses synthetic training data and is not validated for real student decisions.

Free web services sleep after inactivity. No production or live MySQL test has been performed yet. See https://render.com/docs/deploy-mysql and https://render.com/docs/free.
