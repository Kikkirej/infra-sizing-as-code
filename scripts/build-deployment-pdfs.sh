#!/bin/bash
# Build PDFs for all deployments with status "export".
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${REPO_ROOT}"

found=0
for json_file in deployments/*.json; do
    [ -f "${json_file}" ] || continue
    if python3 -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get('status')=='export' else 1)" "${json_file}"; then
        name="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['name'])" "${json_file}")"
        echo "Building PDF for deployment: ${name}"
        python3 build_deployment.py "${name}"
        found=1
    fi
done

if [ "${found}" -eq 0 ]; then
    echo "No deployments with status 'export' found — nothing to build."
fi
