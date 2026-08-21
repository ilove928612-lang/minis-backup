#!/bin/sh
# Three-Layer Loop Auto Service v3
# Uses --from-file to avoid shell Chinese encoding issues

TRIGGER="/var/minis/skills/loop-engineering/scripts/loop-trigger.py"
CHAT_FILE="/var/minis/shared/chat_history.json"
LOG="/tmp/three-layer-loop.log"
PID_FILE="/tmp/loop-svc.pid"
STATE_FILE="/tmp/loop-svc-state.json"
MSG_FILE="/tmp/loop-svc-msg.txt"
SELF_PID=$$

log() {
    echo "[$(date '+%a %b %d %H:%M:%S LCL %Y')] $*" >> "$LOG"
}

echo "$SELF_PID" > "$PID_FILE"
log "Service STARTED pid=$SELF_PID (v3 with --from-file)"

while true; do
    # Python handles all state I/O to avoid shell encoding
    LAST=$(python3 -c "
import json
try:
    d=json.load(open('$STATE_FILE'))
    print(d.get('last_msg',''))
except: print('')
" 2>/dev/null)

    CURRENT=$(python3 -c "
import json
try:
    d=json.load(open('$CHAT_FILE'))
    msgs=[m for m in d.get('messages',[]) if m.get('role')=='user']
    if msgs: print(msgs[-1].get('content',''))
except: print('')
" 2>/dev/null)

    if [ -n "$CURRENT" ] && [ "$CURRENT" != "$LAST" ]; then
        log "New user msg detected"
        # Write message to file (avoids argv encoding issues)
        python3 -c "
import json
d=json.load(open('$CHAT_FILE'))
msgs=[m for m in d.get('messages',[]) if m.get('role')=='user']
if msgs: open('$MSG_FILE','w').write(msgs[-1].get('content',''))
" 2>/dev/null

        # Trigger loop using --from-file (shell-safe, no Chinese in argv)
        RESULT=$(python3 "$TRIGGER" --from-file "$MSG_FILE" 2>&1)
        log "Result: $RESULT"

        # Save state
        python3 -c "
import json, datetime
with open('$CHAT_FILE') as f: d=json.load(f)
msgs=[m for m in d.get('messages',[]) if m.get('role')=='user']
last=msgs[-1].get('content','') if msgs else ''
json.dump({'last_msg':last,'updated':datetime.datetime.now().isoformat()}, open('$STATE_FILE','w'), ensure_ascii=False)
" 2>/dev/null
        log "Loop done."
    fi

    sleep 2
done
