#!/usr/bin/env bash
# Google Sheet (Data_Label, Data_Code) -> data.json ở gốc repo. Chỉ ghi lại khi dữ liệu đổi.
set -euo pipefail
: "${SHEET_ID:?Thiếu SHEET_ID (GitHub secret)}"
: "${DASH_PASS:?Thiếu DASH_PASS (GitHub secret: mật khẩu xem dashboard)}"
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
W="$(mktemp -d)"; cd "$W"
SID=$(printf '%s' "$SHEET_ID" | tr -d '[:space:]' | sed -E 's#.*/spreadsheets/d/([^/?#]+).*#\1#')
echo "SHEET_ID: ${#SID} ký tự (đúng là 44)"
base="https://docs.google.com/spreadsheets/d/${SID}/gviz/tq?tqx=out:csv&sheet="
get() {
  code=$(curl -sSL -o "$2" -w '%{http_code}' "${base}$1")
  if [ "$code" != "200" ] || grep -qi '<html' "$2"; then
    echo "LỖI: không đọc được sheet '$1' (HTTP $code). Kiểm tra secret SHEET_ID và Sheet để 'Anyone with the link can view'."; exit 1
  fi
}
get Data_Label label.csv
get Data_Code code.csv
python3 "$HERE/build_data.py" label.csv code.csv data.json "$HERE/config.json"
NEW=$( { python3 -c "import json,hashlib;d=json.load(open('data.json'));d.pop('updated',None);print(hashlib.sha1(json.dumps(d,sort_keys=True).encode()).hexdigest())"; sha1sum "$HERE/../index.html" | cut -c1-12; } | tr '\n' ' ')
OLD=$(cat "$ROOT/data.sha" 2>/dev/null || true)
if [ "$NEW" = "$OLD" ]; then echo "Không có thay đổi"; exit 0; fi
echo "$NEW" > "$ROOT/data.sha"
python3 "$HERE/encrypt.py" data.json "$ROOT/data.enc.json"
rm -f "$ROOT/data.json"
