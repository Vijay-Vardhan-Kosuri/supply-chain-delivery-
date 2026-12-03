"""
Implement 32 incremental Pull Requests and 39 real commits for Developer 1
(Backend Architecture, Auth, RBAC, Core Logistics APIs & Tests) from the
LogiSense Intelligence project into a target GitHub repository.

Usage:
  1. Build and verify all 32 branches & 39 commits locally:
     python scripts/implement_dev1_32_prs.py --build-only --author-name "Your Name" --author-email "you@example.com"

  2. Push all 32 branches and open all 32 Pull Requests on GitHub:
     $env:GITHUB_TOKEN="<your_pat_with_repo_scope>"
     python scripts/implement_dev1_32_prs.py --repo "<owner>/<repo>" --author-name "Your Name" --author-email "you@example.com" --push

  3. Optional: also merge each opened PR cleanly into main after opening:
     python scripts/implement_dev1_32_prs.py --repo "<owner>/<repo>" --author-name "Your Name" --author-email "you@example.com" --push --merge
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Callable, List

SOURCE_ROOT = Path(__file__).resolve().parent.parent
WORK_REPO = Path(r"C:\Users\HP\.gemini\antigravity\scratch\logisense_dev1_prs")


def run(cmd, cwd=WORK_REPO, check=True, env=None):
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    res = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        env=merged_env,
        shell=isinstance(cmd, str),
    )
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({cmd}):\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
    return res


def _force_remove_readonly(func, path, exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def copy_from_source(rel_paths: List[str]):
    for rel in rel_paths:
        src = SOURCE_ROOT / rel
        if not src.exists():
            raise FileNotFoundError(f"Expected source file missing: {src}")
        dst = WORK_REPO / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def write_file(rel_path: str, content: str):
    dst = WORK_REPO / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(content, encoding="utf-8")


def commit_changes(message: str):
    run(["git", "add", "-A"])
    status = run(["git", "status", "--porcelain"]).stdout.strip()
    if not status:
        raise RuntimeError(f"Nothing to commit for: {message}")
    run(["git", "commit", "-m", message])


def prepare_workspace(repo_full_name: str | None, author_name: str, author_email: str, token: str | None):
    if WORK_REPO.exists():
        shutil.rmtree(WORK_REPO, onexc=_force_remove_readonly)

    if repo_full_name and token:
        auth_url = f"https://x-access-token:{token}@github.com/{repo_full_name}.git"
        print(f"Cloning https://github.com/{repo_full_name}.git into {WORK_REPO}...")
        subprocess.run(["git", "clone", auth_url, str(WORK_REPO)], check=True)
        run(["git", "config", "user.name", author_name])
        run(["git", "config", "user.email", author_email])

        # Ensure `main` branch exists on remote
        branches_out = run(["git", "branch", "-a"]).stdout
        if "origin/main" in branches_out:
            run(["git", "checkout", "-B", "main", "origin/main"])
        else:
            run(["git", "checkout", "-B", "main"])
            readme_path = WORK_REPO / "README.md"
            if not readme_path.exists():
                write_file("README.md", "# LogiSense Intelligence\n\nSupply Chain & Delivery Optimization Intelligence Platform.\n")
                commit_changes("chore: initialize main branch")
            else:
                run(["git", "commit", "--allow-empty", "-m", "chore: initialize main baseline"])
            run(["git", "push", "-u", "origin", "main"])
    else:
        WORK_REPO.mkdir(parents=True, exist_ok=True)
        run(["git", "init", "-b", "main"])
        run(["git", "config", "user.name", author_name])
        run(["git", "config", "user.email", author_email])
        write_file("README.md", "# LogiSense Intelligence\n\nSupply Chain & Delivery Optimization Intelligence Platform.\n")
        commit_changes("chore: initialize main baseline")


def build_all_prs(repo_full_name: str | None, author_name: str, author_email: str, token: str | None):
    prepare_workspace(repo_full_name, author_name, author_email, token)

    prs = []

    def create_pr(pr_id: str, branch: str, title: str, body: str, fn: Callable[[], None]):
        run(["git", "checkout", "-B", branch, "main"])
        fn()
        prs.append({"id": pr_id, "branch": branch, "base": "main", "title": title, "body": body})

    # PR #001 (1 commit)
    def p01():
        copy_from_source([".gitignore", ".env.example"])
        commit_changes("chore(repo): add .gitignore and .env.example configuration template")

    create_pr("PR #001", "chore/repo-foundation", "Initialize repository ignore rules and env template",
              "Adds .gitignore and .env.example for Django, MySQL, JWT, and Vite settings.", p01)

    # PR #002 (1 commit)
    def p02():
        copy_from_source(["scripts/mysql_setup.sql"])
        commit_changes("feat(db): add MySQL 8.0 UTF8MB4 schema initialization script")

    create_pr("PR #002", "feat/mysql-init-script", "Add MySQL 8.0 database and privilege setup script",
              "Initializes logisense_db with utf8mb4_unicode_ci and local privilege grants.", p02)

    # PR #003 (1 commit)
    def p03():
        copy_from_source(["backend/requirements.txt"])
        commit_changes("chore(backend): add Python dependencies in backend/requirements.txt")

    create_pr("PR #003", "feat/backend-requirements", "Add Django, DRF, JWT, PyMySQL, and ML backend dependencies",
              "Defines pinned backend dependencies for Django, DRF, SimpleJWT, PyMySQL, and ML runtime.", p03)

    # PR #004 (1 commit)
    def p04():
        copy_from_source(["backend/manage.py", "backend/config/__init__.py", "backend/config/wsgi.py"])
        commit_changes("feat(config): wire PyMySQL driver and Django manage.py entrypoint")

    create_pr("PR #004", "feat/django-entrypoint", "Configure Django entrypoint, WSGI, and PyMySQL driver",
              "Configures manage.py path resolution, WSGI app, and PyMySQL MySQLdb compatibility.", p04)

    # PR #005 (1 commit)
    def p05():
        copy_from_source(["backend/config/settings.py"])
        commit_changes("feat(settings): configure JWT rotation, CORS, password validators, and DB_ENGINE toggle")

    create_pr("PR #005", "feat/django-settings-jwt", "Configure DRF, SimpleJWT, CORS, and MySQL/SQLite settings",
              "Configures DRF auth/filtering/pagination, SimpleJWT blacklisting, password policies, and MySQL/SQLite switch.", p05)

    # PR #006 (1 commit)
    def p06():
        copy_from_source(["backend/config/urls.py"])
        commit_changes("feat(urls): wire /api/v1/health/ and all domain app routers")

    create_pr("PR #006", "feat/api-root-routing", "Mount root API v1 URL routing and health endpoint",
              "Exposes /api/v1/health/ and mounts all 13 LogiSense Django apps.", p06)

    # PR #007 (1 commit)
    def p07():
        copy_from_source([
            "backend/apps/audit/__init__.py",
            "backend/apps/audit/apps.py",
            "backend/apps/audit/models.py",
            "backend/apps/audit/migrations/__init__.py",
            "backend/apps/audit/migrations/0001_initial.py",
        ])
        commit_changes("feat(audit): create indexed AuditLog model and initial migration")

    create_pr("PR #007", "feat/audit-models", "Implement immutable AuditLog model and migration",
              "Tracks actor, role, action type, resource metadata, and IP address with composite indexes.", p07)

    # PR #008 (2 commits)
    def p08():
        copy_from_source(["backend/apps/audit/exceptions.py"])
        commit_changes("feat(audit): add log_audit helper, IP extractor, and custom DRF exception handler")
        copy_from_source(["backend/apps/audit/urls.py"])
        commit_changes("feat(audit): add filterable AuditLogListView gated by audit.view permission")

    create_pr("PR #008", "feat/audit-exceptions-api", "Add audit helpers, exception handler, and AuditLog API",
              "Provides centralized audit logging utility and read-only AuditLog endpoint.", p08)

    # PR #009 (1 commit)
    def p09():
        copy_from_source([
            "backend/apps/rbac/__init__.py",
            "backend/apps/rbac/apps.py",
            "backend/apps/rbac/models.py",
            "backend/apps/rbac/migrations/__init__.py",
            "backend/apps/rbac/migrations/0001_initial.py",
        ])
        commit_changes("feat(rbac): implement Permission, Role hierarchy, and UserRole models")

    create_pr("PR #009", "feat/rbac-models", "Design Permission, Role, and UserRole RBAC schema",
              "Creates normalized hierarchical RBAC models and initial migration.", p09)

    # PR #010 (1 commit)
    def p10():
        copy_from_source(["backend/apps/rbac/permissions.py"])
        commit_changes("feat(rbac): implement HasRBACPermission, require_permissions, and Super Admin guard")

    create_pr("PR #010", "feat/rbac-permissions", "Build backend RBAC permission evaluators and decorators",
              "Enforces backend-level authorization checks across all DRF views.", p10)

    # PR #011 (1 commit)
    def p11():
        copy_from_source(["backend/apps/rbac/urls.py"])
        commit_changes("feat(rbac): add RoleListCreateView, RoleDetailView, and PermissionListView")

    create_pr("PR #011", "feat/rbac-api", "Add Role and Permission CRUD endpoints",
              "Allows Super Admin role/permission configuration while protecting system roles.", p11)

    # PR #012 (1 commit)
    def p12():
        copy_from_source([
            "backend/apps/organizations/__init__.py",
            "backend/apps/organizations/apps.py",
            "backend/apps/organizations/models.py",
            "backend/apps/organizations/migrations/__init__.py",
            "backend/apps/organizations/migrations/0001_initial.py",
        ])
        commit_changes("feat(orgs): add Organization, Region, and Branch models and migration")

    create_pr("PR #012", "feat/organizations-models", "Create Organization, Region, and Branch models",
              "Defines enterprise organizational hierarchy and regional boundaries.", p12)

    # PR #013 (1 commit)
    def p13():
        copy_from_source(["backend/apps/organizations/urls.py"])
        commit_changes("feat(orgs): register organization, region, and branch ViewSets")

    create_pr("PR #013", "feat/organizations-api", "Expose Organization, Region, and Branch REST APIs",
              "Provides read endpoints and Super Admin write protection for organizational units.", p13)

    # PR #014 (2 commits)
    def p14():
        copy_from_source([
            "backend/apps/accounts/__init__.py",
            "backend/apps/accounts/apps.py",
            "backend/apps/accounts/models.py",
        ])
        commit_changes("feat(accounts): create custom User model with lockout tracking and LoginHistory")
        copy_from_source([
            "backend/apps/accounts/migrations/__init__.py",
            "backend/apps/accounts/migrations/0001_initial.py",
            "backend/apps/accounts/migrations/0002_initial.py",
        ])
        commit_changes("feat(accounts): add initial user and token reset migrations")

    create_pr("PR #014", "feat/accounts-models", "Implement custom User, LoginHistory, and PasswordResetToken models",
              "Adds email-based User model with failed-login lockout and login audit history.", p14)

    # PR #015 (1 commit)
    def p15():
        copy_from_source(["backend/apps/accounts/serializers.py"])
        commit_changes("feat(accounts): add CustomerRegisterSerializer and admin user serializers")

    create_pr("PR #015", "feat/accounts-serializers", "Add account, registration, and admin user serializers",
              "Enforces password validation and role-safe serialization for public and admin flows.", p15)

    # PR #016 (2 commits)
    def p16():
        copy_from_source(["backend/apps/accounts/views.py"])
        commit_changes("feat(auth): implement LoginView lockout, CustomerRegisterView, and UserManagementViewSet")
        copy_from_source(["backend/apps/accounts/urls.py"])
        commit_changes("feat(auth): wire JWT auth, password reset, login history, and user routes")

    create_pr("PR #016", "feat/accounts-auth-api", "Build JWT auth, password reset, and user management endpoints",
              "Implements login/logout blacklisting, customer-only signup, password reset, and user CRUD.", p16)

    # PR #017 (1 commit)
    def p17():
        copy_from_source([
            "backend/apps/warehouses/__init__.py",
            "backend/apps/warehouses/apps.py",
            "backend/apps/warehouses/models.py",
            "backend/apps/warehouses/migrations/__init__.py",
            "backend/apps/warehouses/migrations/0001_initial.py",
        ])
        commit_changes("feat(warehouses): add Warehouse model and capacity utilization properties")

    create_pr("PR #017", "feat/warehouses-models", "Implement Warehouse model and migration",
              "Models fulfillment, sortation, cross-dock, and last-mile hubs with occupancy tracking.", p17)

    # PR #018 (1 commit)
    def p18():
        copy_from_source(["backend/apps/warehouses/urls.py"])
        commit_changes("feat(warehouses): scope Warehouse Managers to assigned hub and add performance action")

    create_pr("PR #018", "feat/warehouses-api", "Add WarehouseViewSet with manager scoping and bottleneck API",
              "Exposes warehouse metrics, inbound/outbound counts, and bottleneck flags.", p18)

    # PR #019 (1 commit)
    def p19():
        copy_from_source([
            "backend/apps/fleet/__init__.py",
            "backend/apps/fleet/apps.py",
            "backend/apps/fleet/models.py",
            "backend/apps/fleet/migrations/__init__.py",
            "backend/apps/fleet/migrations/0001_initial.py",
        ])
        commit_changes("feat(fleet): add Vehicle fuel/capacity specs and DeliveryAgent models")

    create_pr("PR #019", "feat/fleet-models", "Create Vehicle and DeliveryAgent models and migration",
              "Tracks vehicle availability, fuel efficiency, and courier roster profiles.", p19)

    # PR #020 (1 commit)
    def p20():
        copy_from_source(["backend/apps/fleet/urls.py"])
        commit_changes("feat(fleet): add Vehicle & DeliveryAgent ViewSets and utilization metrics")

    create_pr("PR #020", "feat/fleet-api", "Expose Fleet & Delivery Agent APIs and utilization summary",
              "Enables vehicle assignment, availability management, and utilization breakdown.", p20)

    # PR #021 (2 commits)
    def p21():
        copy_from_source([
            "backend/apps/shipments/__init__.py",
            "backend/apps/shipments/apps.py",
            "backend/apps/shipments/models.py",
        ])
        commit_changes("feat(shipments): add 11-status Shipment, ShipmentEvent, and CustomerFeedback models")
        copy_from_source([
            "backend/apps/shipments/migrations/__init__.py",
            "backend/apps/shipments/migrations/0001_initial.py",
        ])
        commit_changes("feat(shipments): add indexed shipments database migration")

    create_pr("PR #021", "feat/shipments-models", "Define Shipment lifecycle, event timeline, and feedback models",
              "Creates Shipment, ShipmentEvent, ShipmentAssignment, CustomerProfile, and CustomerFeedback.", p21)

    # PR #022 (1 commit)
    def p22():
        copy_from_source(["backend/apps/shipments/serializers.py"])
        commit_changes("feat(shipments): add ShipmentSerializer and CustomerSafeShipmentSerializer")

    create_pr("PR #022", "feat/shipments-serializers", "Build Shipment and customer-safe serializers",
              "Auto-computes Haversine route distance and masks internal fields from customer responses.", p22)

    # PR #023 (2 commits)
    def p23():
        copy_from_source(["backend/apps/shipments/views.py"])
        commit_changes("feat(shipments): implement role-scoped lifecycle, tracking, assign, and feedback views")
        copy_from_source(["backend/apps/shipments/urls.py"])
        commit_changes("feat(shipments): wire shipment and customer feedback REST routes")

    create_pr("PR #023", "feat/shipments-api", "Implement ShipmentViewSet with 7-role isolation and lifecycle transitions",
              "Enforces strict queryset isolation, status transition guards, event logging, and tracking lookup.", p23)

    # PR #024 (2 commits)
    def p24():
        copy_from_source([
            "backend/apps/deliveries/__init__.py",
            "backend/apps/deliveries/apps.py",
            "backend/apps/deliveries/models.py",
            "backend/apps/deliveries/migrations/__init__.py",
            "backend/apps/deliveries/migrations/0001_initial.py",
        ])
        commit_changes("feat(deliveries): add DeliveryRecord schedule and POD verification model")
        copy_from_source(["backend/apps/deliveries/urls.py"])
        commit_changes("feat(deliveries): add agent-scoped DeliveryRecordViewSet API")

    create_pr("PR #024", "feat/deliveries-module", "Implement DeliveryRecord schedules and POD verification API",
              "Tracks daily delivery windows, attempt counts, and proof-of-delivery verification.", p24)

    # PR #025 (1 commit)
    def p25():
        copy_from_source([
            "backend/apps/notifications/__init__.py",
            "backend/apps/notifications/apps.py",
            "backend/apps/notifications/models.py",
            "backend/apps/notifications/migrations/__init__.py",
            "backend/apps/notifications/migrations/0001_initial.py",
        ])
        commit_changes("feat(notifications): add Notification and OperationalAlert models")

    create_pr("PR #025", "feat/notifications-models", "Create Notification and OperationalAlert models",
              "Models user-facing shipment notifications and acknowledgable operational exception alerts.", p25)

    # PR #026 (1 commit)
    def p26():
        copy_from_source(["backend/apps/notifications/urls.py"])
        commit_changes("feat(notifications): add acknowledge/resolve alert workflow and mark-read APIs")

    create_pr("PR #026", "feat/notifications-api", "Expose Notifications and Operational Alerts REST APIs",
              "Supports alert acknowledgment, resolution audit logging, and notification read toggles.", p26)

    # PR #027 (1 commit)
    def p27():
        copy_from_source([
            "backend/apps/rbac/management/__init__.py",
            "backend/apps/rbac/management/commands/__init__.py",
            "backend/apps/rbac/management/commands/bootstrap_logisense.py",
        ])
        commit_changes("feat(bootstrap): add bootstrap_logisense command for RBAC, Super Admin, and demo data")

    create_pr("PR #027", "feat/bootstrap-command", "Add bootstrap_logisense management command",
              "Seeds 36 RBAC permissions, 7 roles, env-configured Super Admin, hubs, fleet, and sample shipments.", p27)

    # PR #028 (2 commits)
    def p28():
        copy_from_source(["pytest.ini"])
        commit_changes("chore(tests): configure pytest.ini testpaths and django_db marker")
        copy_from_source(["tests/conftest.py"])
        commit_changes("test(setup): add Django test bootstrap fixture in tests/conftest.py")

    create_pr("PR #028", "test/pytest-conftest", "Configure pytest runner and Django test fixtures",
              "Sets up pytest markers and automated migration/bootstrap fixture.", p28)

    # PR #029 (1 commit)
    def p29():
        copy_from_source(["tests/test_rbac_and_auth.py"])
        commit_changes("test(rbac): verify customer-only public signup and 403 boundaries across all 7 roles")

    create_pr("PR #029", "test/rbac-auth-tests", "Add authentication and 7-role RBAC enforcement tests",
              "Verifies privilege escalation blocks and endpoint access control across every role.", p29)

    # PR #030 (1 commit)
    def p30():
        copy_from_source(["tests/test_shipments_and_lifecycle.py"])
        commit_changes("test(shipments): verify creation, tracking isolation, assignment, and status lifecycle")

    create_pr("PR #030", "test/shipment-lifecycle-tests", "Add shipment lifecycle and isolation integration tests",
              "Validates customer isolation, assignment, status transitions, and event timeline updates.", p30)

    # PR #031 (1 commit)
    def p31():
        copy_from_source(["documentation/RBAC_AND_API.md"])
        commit_changes("docs(api): document 7-role RBAC matrix and REST API endpoints")

    create_pr("PR #031", "docs/rbac-api-docs", "Document RBAC matrix and REST API reference",
              "Documents role scopes, restrictions, and all /api/v1/ resource endpoints.", p31)

    # PR #032 (1 commit)
    def p32():
        lines = [
            "# Developer 1 — 32 Pull Requests & 39 Commits Report\n",
            f"Author: `{author_name}` (`{author_email}`)\n",
            "| PR # | Branch | Title | Commits |",
            "| --- | --- | --- | ---: |",
        ]
        for p in prs:
            cnt = int(run(["git", "rev-list", "--count", f"{p['base']}..{p['branch']}"]).stdout.strip())
            lines.append(f"| {p['id']} | `{p['branch']}` | {p['title']} | {cnt} |")
        lines.append("| PR #032 | `docs/dev1-pr-report` | Add Developer 1 32-PR execution summary | 1 |")
        write_file("documentation/DEV1_32_PRS_REPORT.md", "\n".join(lines) + "\n")
        commit_changes("docs(workflow): add DEV1_32_PRS_REPORT.md cataloging all 32 PRs and 39 commits")

    create_pr("PR #032", "docs/dev1-pr-report", "Add Developer 1 32-PR execution summary",
              "Catalogs all 32 Developer 1 Backend/RBAC Pull Requests and 39 commits.", p32)

    total_commits = 0
    for p in prs:
        cnt = int(run(["git", "rev-list", "--count", f"{p['base']}..{p['branch']}"]).stdout.strip())
        total_commits += cnt
        print(f"  {p['id']} | {p['branch']} | commits={cnt}")
    print(f"\nTOTAL_PRS={len(prs)} TOTAL_COMMITS={total_commits}")
    return prs


def push_and_open_prs(prs, repo_full_name: str, token: str, merge_prs: bool = False):
    from github import Github

    auth_url = f"https://x-access-token:{token}@github.com/{repo_full_name}.git"
    clean_url = f"https://github.com/{repo_full_name}.git"
    run(["git", "remote", "set-url", "origin", auth_url])

    try:
        branches = [p["branch"] for p in prs]
        print(f"Pushing {len(branches)} branches to origin...")
        for i in range(0, len(branches), 12):
            chunk = branches[i : i + 12]
            run(["git", "push", "-u", "origin", *chunk])

        gh = Github(token)
        repo = gh.get_repo(repo_full_name)
        existing = {pr.head.ref: pr for pr in repo.get_pulls(state="all")}

        opened_or_existing = []
        created = 0
        for meta in prs:
            b = meta["branch"]
            if b in existing:
                pr = existing[b]
                print(f"PR already exists for {b}: #{pr.number}")
            else:
                pr = repo.create_pull(
                    title=meta["title"],
                    body=meta["body"],
                    head=b,
                    base=meta["base"],
                )
                created += 1
                print(f"Opened PR #{pr.number}: {pr.title}")
            opened_or_existing.append(pr)

        if merge_prs:
            merged_count = 0
            for pr in opened_or_existing:
                if pr.state == "open":
                    res = pr.merge(merge_method="merge")
                    if res.merged:
                        merged_count += 1
                        print(f"Merged PR #{pr.number}: {pr.title}")
            print(f"Merged {merged_count} Pull Requests into main.")

        print(f"\nCOMPLETE: Opened {created} new Pull Requests on {repo_full_name}.")
    finally:
        run(["git", "remote", "set-url", "origin", clean_url], check=False)


def main():
    parser = argparse.ArgumentParser(description="Build and push Developer 1's 32 PRs & 39 commits for LogiSense Intelligence.")
    parser.add_argument("--repo", default="", help="GitHub repository in 'owner/repo' format (required with --push).")
    parser.add_argument("--author-name", default=os.getenv("GIT_AUTHOR_NAME", "Developer 1"), help="Your Git author name.")
    parser.add_argument("--author-email", default=os.getenv("GIT_AUTHOR_EMAIL", "dev1@logisense.io"), help="Your GitHub email.")
    parser.add_argument("--build-only", action="store_true", help="Build and verify all 32 branches & 39 commits locally only.")
    parser.add_argument("--push", action="store_true", help="Push branches and open PRs on GitHub using GITHUB_TOKEN.")
    parser.add_argument("--merge", action="store_true", help="Also merge opened PRs cleanly into main (use with --push).")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.push:
        if not token:
            print("ERROR: GITHUB_TOKEN environment variable is required with --push.", file=sys.stderr)
            sys.exit(1)
        if not args.repo or "/" not in args.repo:
            print("ERROR: --repo '<owner>/<repo>' is required with --push.", file=sys.stderr)
            sys.exit(1)

    prs = build_all_prs(
        repo_full_name=args.repo if args.push else None,
        author_name=args.author_name,
        author_email=args.author_email,
        token=token if args.push else None,
    )
    if args.push:
        push_and_open_prs(prs, args.repo, token, merge_prs=args.merge)


if __name__ == "__main__":
    main()
