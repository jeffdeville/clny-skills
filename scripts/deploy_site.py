"""Fill in the front page and upload it. The release workflow runs this. A CLNY run never does."""
import json
import os
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/clny-deliver-outcome"))
from publish import put  # noqa: E402

NAMES = ("CLNY_SITE_URL", "CLNY_SITE_ID", "CLNY_SITE_SECRET", "CLNY_PAGES_URL", "CLNY_LIST_ID", "CLNY_LIST_SECRET")


def page(values, region):
    """The page carries a key that can only read the pages. Its readers can already open them all."""
    pages = values["CLNY_PAGES_URL"].rstrip("/")
    config = dict(pages=pages, region=region, id=values["CLNY_LIST_ID"], secret=values["CLNY_LIST_SECRET"])
    address = urlsplit(pages)
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    for slot, value in (("__CONFIG__", json.dumps(config).replace("<", "\\u003c")),
                        ("__ORIGIN__", f"{address.scheme}://{address.netloc}")):
        if html.count(slot) != 1:
            raise SystemExit(f"Expected one {slot} in site/index.html")
        html = html.replace(slot, value)
    return html.encode()


def main():
    values = {name: os.environ.get(name) for name in NAMES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise SystemExit("Set " + ", ".join(missing))
    region = os.environ.get("CLNY_SITE_REGION") or "us-east-1"
    try:
        put(values["CLNY_SITE_URL"].rstrip("/") + "/index.html", page(values, region),
            key_id=values["CLNY_SITE_ID"], secret=values["CLNY_SITE_SECRET"], region=region,
            headers={"content-type": "text/html; charset=utf-8", "cache-control": "no-cache"})
    except URLError as error:
        # Public logs. Never print the address.
        raise SystemExit(f"Front page not deployed: {getattr(error, 'code', None) or error.reason}") from None
    print("Front page deployed.")


if __name__ == "__main__":
    main()
