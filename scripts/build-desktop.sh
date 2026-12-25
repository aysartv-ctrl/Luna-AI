#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"
npm ci
npm run build

cd "$ROOT"
python3 -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean backend/luna-backend.spec

TRIPLE="$(rustc -Vv | awk '/^host:/ {print $2}')"
mkdir -p desktop/src-tauri/binaries
if [[ "$TRIPLE" == *windows* ]]; then
  cp dist/luna-backend.exe "desktop/src-tauri/binaries/luna-backend-${TRIPLE}.exe"
else
  cp dist/luna-backend "desktop/src-tauri/binaries/luna-backend-${TRIPLE}"
  chmod +x "desktop/src-tauri/binaries/luna-backend-${TRIPLE}"
fi

cd "$ROOT/desktop"
npm install
npm run tauri build
