# LogiSense Intelligence — MySQL 8.0 Deployment & Recovery Runbook

1. Execute `scripts/mysql_setup.sql` as a privileged MySQL user to provision `logisense_db` (`utf8mb4_unicode_ci`) and `logisense_user`.
2. Set `DB_ENGINE=mysql`, `DB_NAME=logisense_db`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT=3306` in `.env`.
3. Run `python backend/manage.py migrate` followed by `python backend/manage.py bootstrap_logisense`.
4. Schedule daily logical backups via `mysqldump --single-transaction --routines logisense_db > backup_$(date +%F).sql`.
5. Verify runtime health via `GET /api/v1/analytics/system-health/` as Super Admin.
