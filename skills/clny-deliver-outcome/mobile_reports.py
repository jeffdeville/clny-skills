"""Bind individually reviewed interactive reports to a private viewer registration and checkpoint."""

import argparse
from hashlib import sha256
import re
import sqlite3
from uuid import uuid4

import mobile_registry as registry


POLICY = (
    "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'self'; connect-src 'none'; worker-src 'none'"
)
# Only trusted, reviewed scripts. Make desktop file references inert, including
# those built by a filter after load. Keep in-page anchors and their touch targets.
ADAPTER = b"""<script>
(() => {
  function localLinks(root) {
    for (const a of root.querySelectorAll('a[href]:not([href^="#"])')) {
      a.removeAttribute("href");
      a.title = "Available on the host only";
      a.setAttribute("aria-disabled", "true");
    }
  }
  new MutationObserver(() => localLinks(document)).observe(document, {
    childList: true, subtree: true, attributes: true, attributeFilter: ["href"]
  });
})();
</script><style>
a[aria-disabled="true"] {color:inherit!important;text-decoration:none!important;cursor:text}
@media(max-width:600px){body{overflow-wrap:anywhere}select,pre{max-width:100%;box-sizing:border-box}}
</style>"""


def approved(run):
    with registry.database() as db:
        if (
            db is None
            or not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='reports'"
            ).fetchone()
        ):
            return []
        return [
            dict(row)
            for row in db.execute(
                """SELECT * FROM reports WHERE project_id=? AND run_id=? AND head=?
               ORDER BY title, id""",
                (run.project, run.id, run.receipt),
            )
        ]


def load(run, sources, row):
    name = row["source"]
    if (
        name not in sources
        or not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.html", name)
        or name == "work-map.html"
    ):
        raise ValueError("Expected a visible HTML source in records")
    path = run.root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Expected a regular report")
    with path.open("rb") as stream:
        content = stream.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024 or sha256(content).hexdigest() != row["digest"]:
        raise ValueError("Report changed or too large")
    content.decode("utf-8")
    start = re.match(rb"\s*<!doctype\s+html\s*>(?:\s*<html\b[^>]*>)?", content, re.I)
    if not start:
        raise ValueError("Expected an HTML5 document")
    return content[: start.end()] + ADAPTER + content[start.end() :]


def approve(run, sources, *, source, title, digest, head):
    if not title.strip() or len(title) > 120 or head != run.receipt:
        raise ValueError("Check the title and current receipt")
    load(run, sources, dict(source=source, digest=digest))
    if registry.catalog().get(run.id) != run:
        raise ValueError("Registration changed")
    with registry.database(write=True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS reports(
            id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id) ON DELETE CASCADE,
            run_id TEXT, head TEXT, source TEXT, title TEXT, digest TEXT,
            UNIQUE(project_id, run_id, source))""")
        # Preserve a bookmark only for an identical approval.
        db.execute(
            """INSERT INTO reports VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(project_id,run_id,source) DO UPDATE SET
            id=excluded.id,head=excluded.head,title=excluded.title,digest=excluded.digest
            WHERE head!=excluded.head OR title!=excluded.title OR digest!=excluded.digest""",
            (uuid4().hex, run.project, run.id, head, source, title, digest),
        )
        return db.execute(
            "SELECT id FROM reports WHERE project_id=? AND run_id=? AND source=?",
            (run.project, run.id, source),
        ).fetchone()[0]


def remove(report_id):
    with registry.database(write=True) as db:
        if (
            db is None
            or not db.execute("DELETE FROM reports WHERE id=?", (report_id,)).rowcount
        ):
            raise ValueError("Report unavailable")


def main():
    import mobile

    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True, dest="action")
    add = actions.add_parser(
        "approve", help="Only for owner-reviewed self-contained HTML"
    )
    for field in ("run", "source", "head", "sha256", "title"):
        add.add_argument("--" + field, required=True)
    actions.add_parser("remove").add_argument("id")
    args = parser.parse_args()
    try:
        if args.action == "remove":
            remove(args.id)
            return
        run = registry.catalog()[args.run]
        _, sources = mobile.verified_map(run)
        key = approve(
            run,
            sources,
            source=args.source,
            title=args.title,
            digest=args.sha256,
            head=args.head,
        )
        print(f"#run={run.id}&report={key}")
    except (KeyError, OSError, ValueError, TypeError, RuntimeError, sqlite3.Error):
        parser.error("Check registration, visible source, review digest and checkpoint")


if __name__ == "__main__":
    main()
