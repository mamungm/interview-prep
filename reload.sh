#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

make || exit 1   # don't reload if the build fails

# reload every Chrome tab whose URL contains the given text
osascript - "${1:-localhost}" <<'EOF'
on run argv
  set match to item 1 of argv
  if application "Google Chrome" is running then
    tell application "Google Chrome"
      repeat with w in windows
        repeat with t in tabs of w
          if URL of t contains match then reload t
        end repeat
      end repeat
    end tell
  end if
end run
EOF