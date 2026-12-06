#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VERSION="${1:-2.2.0}"
APP_NAME="Veyl"
DIST_DIR="$SCRIPT_DIR/dist"
APP_DIR="$DIST_DIR/${APP_NAME}.app"
CONTENTS="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS/MacOS"
RES_DIR="$CONTENTS/Resources"

echo "[1/5] Running Swift unit & security tests..."
swift test

echo "[2/5] Building release binary (Swift)..."
swift build -c release

BIN_DIR="$(swift build -c release --show-bin-path)"
BIN_PATH="$BIN_DIR/$APP_NAME"
if [[ ! -f "$BIN_PATH" ]]; then
  echo "ERROR: Built binary not found at $BIN_PATH"
  exit 1
fi

echo "[3/5] Generating Veyl.icns icon from PNG..."
rm -rf "$DIST_DIR"
mkdir -p "$MACOS_DIR" "$RES_DIR"

ICONSET="$DIST_DIR/Veyl.iconset"
mkdir -p "$ICONSET"
SRC_PNG="$SCRIPT_DIR/Sources/VeylApp/Resources/veyl_logo.png"
for sz in 16 32 128 256; do
  sips -z "$sz" "$sz" "$SRC_PNG" --out "$ICONSET/icon_${sz}x${sz}.png" >/dev/null
  dbl=$((sz * 2))
  sips -z "$dbl" "$dbl" "$SRC_PNG" --out "$ICONSET/icon_${sz}x${sz}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$RES_DIR/Veyl.icns"
rm -rf "$ICONSET"

echo "[4/5] Assembling ${APP_NAME}.app bundle..."
cp "$BIN_PATH" "$MACOS_DIR/$APP_NAME"
chmod +x "$MACOS_DIR/$APP_NAME"
cp "$SRC_PNG" "$RES_DIR/veyl_logo.png"

# Copy SwiftPM resource bundle if generated
for b in "$BIN_DIR"/*.bundle; do
  if [[ -d "$b" ]]; then
    cp -R "$b" "$RES_DIR/"
  fi
done

cat > "$CONTENTS/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleExecutable</key>
  <string>${APP_NAME}</string>
  <key>CFBundleIconFile</key>
  <string>Veyl</string>
  <key>CFBundleIdentifier</key>
  <string>com.yokebone.veyl</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>${APP_NAME}</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>${VERSION}</string>
  <key>CFBundleVersion</key>
  <string>${VERSION}</string>
  <key>LSMinimumSystemVersion</key>
  <string>13.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
EOF

echo "[5/5] Ad-hoc signing and packaging Veyl-macOS.zip..."
codesign --force --deep --sign - "$APP_DIR"
(cd "$DIST_DIR" && ditto -c -k --sequesterRsrc --keepParent "${APP_NAME}.app" "Veyl-macOS.zip")
ls -lh "$DIST_DIR/Veyl-macOS.zip"
