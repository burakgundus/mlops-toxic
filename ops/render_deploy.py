"""Request an image-backed Render deployment without exposing the deploy hook."""

import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


def main() -> None:
    hook = urlsplit(os.getenv("RENDER_DEPLOY_HOOK", ""))
    params = dict(parse_qsl(hook.query))
    image = os.getenv("RELEASE_IMAGE", "")
    if (
        hook.scheme != "https"
        or hook.netloc != "api.render.com"
        or not hook.path.startswith("/deploy/srv-")
        or not params.get("key")
    ):
        raise SystemExit("Configure a valid Render deploy hook in GitHub Actions secrets.")
    if not re.fullmatch(r"ghcr\.io/burakgundus/mlops-toxic-demo@sha256:[0-9a-f]{64}", image):
        raise SystemExit("The release must reference a verified digest in the demo package.")
    params["imgURL"] = image
    url = urlunsplit((hook.scheme, hook.netloc, hook.path, urlencode(params), ""))
    try:
        with urlopen(Request(url, method="POST"), timeout=30) as response:
            if response.status not in (200, 202):
                raise SystemExit(f"Render did not accept the deploy, HTTP {response.status}.")
    except HTTPError as exc:
        raise SystemExit(f"Render rejected the deploy, HTTP {exc.code}.") from None
    except (OSError, URLError):
        raise SystemExit("Could not reach the Render deploy hook.") from None
    print(f"Render accepted the deploy for {image}.")


if __name__ == "__main__":
    main()
