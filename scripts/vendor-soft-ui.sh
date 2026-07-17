#!/bin/bash
#
# Re-download the soft-ui-dashboard assets served from chatbot/static/soft-ui/.
#
# The version is pinned to v1.0.6 on purpose -- dashboard.html was built against
# it (hence its old ?v=1.0.6 cache-buster). Do not move this to @main:
#
#   * @main renames --bs-font-sans-serif from "Open Sans" to "Inter". The page
#     loads Open Sans and the variable carries no fallback, so every body rule
#     resolves to nothing and the whole dashboard renders in the browser's
#     default serif.
#   * @main's assets/fonts/nucleo-icons.* are corrupt (the woff2 declares 8687
#     bytes for a 15432 byte file, numTables 49085, totalSfntSize 0). The bytes
#     are identical on jsDelivr and raw.githubusercontent, so it is broken at
#     source, not in transit. v1.0.6's fonts are intact.
#
# Upstream: https://github.com/creativetimofficial/soft-ui-dashboard (MIT)
#
set -euo pipefail

VERSION="v1.0.6"
REPO="https://cdn.jsdelivr.net/gh/creativetimofficial/soft-ui-dashboard@${VERSION}/assets"
DEST="$(cd "$(dirname "$0")/.." && pwd)/chatbot/static/soft-ui"

mkdir -p "$DEST"/{css,fonts,js/core,js/plugins}

FILES=(
  "css/nucleo-icons.css"
  "css/nucleo-svg.css"
  "css/soft-ui-dashboard.min.css"
  "fonts/nucleo-icons.eot"
  "fonts/nucleo-icons.svg"
  "fonts/nucleo-icons.ttf"
  "fonts/nucleo-icons.woff"
  "fonts/nucleo-icons.woff2"
  "js/core/popper.min.js"
  "js/core/bootstrap.min.js"
  "js/plugins/perfect-scrollbar.min.js"
  "js/plugins/smooth-scrollbar.min.js"
  "js/plugins/chartjs.min.js"
  "js/soft-ui-dashboard.min.js"
)

for f in "${FILES[@]}"; do
  code=$(curl -sL -w "%{http_code}" "$REPO/$f" -o "$DEST/$f")
  size=$(stat -c %s "$DEST/$f")
  printf "%s %8s bytes  %s\n" "$code" "$size" "$f"
  if [ "$code" != "200" ] || [ "$size" -lt 100 ]; then
    echo "FAILED: $f" >&2
    exit 1
  fi
done

# The directory layout above is load-bearing: nucleo-icons.css references
# ../fonts/nucleo-icons.*, and Django's ManifestStaticFilesStorage rewrites
# those relative URLs to hashed filenames during collectstatic.

# soft-ui-dashboard.min.js ends with a sourceMappingURL pointing at
# _site_dashboard_free/assets/js/dashboard-free.js.map, which 404s upstream.
# ManifestStaticFilesStorage resolves that reference and aborts collectstatic
# with MissingFileError, so drop the dead comment.
python3 - "$DEST/js/soft-ui-dashboard.min.js" <<'PY'
import re, sys
path = sys.argv[1]
source = open(path, encoding="utf-8").read()
stripped, count = re.subn(r"\s*//# sourceMappingURL=\S*\s*$", "\n", source)
open(path, "w", encoding="utf-8").write(stripped)
print(f"stripped {count} dead sourceMappingURL comment")
PY

echo "vendored soft-ui-dashboard ${VERSION} into ${DEST}"
