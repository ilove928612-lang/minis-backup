#!/usr/bin/env python3
"""UserPromptSubmit handler: filter sensitive info + three-layer loop"""

import os
import sys
import json
import subprocess

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))

# Patched sensitive filter — receives text directly instead of re-reading stdin
import re as _re

def handle_sensitive_filter_direct(text: str) -> bool:
    """Run sensitive info filter on provided text. Returns True if warning emitted."""
    patterns = [
        (r'(?i)(sk-[a-zA-Z0-9]{20,})', 'possible API Key (sk-...)'),
        (r'(?i)(api_key|apikey)\s*[:=]\s*["\'][^"\']{8,}', 'possible API Key'),
        (r'(?i)(secret|token|password)\s*[:=]\s*["\'][^"\']{8,}', 'possible secret/token/password'),
        (r'(?i)ANGES_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|VOLC_API_KEY', 'env var with API Key'),
    ]
    warnings = []
    for pattern, desc in patterns:
        if _re.search(pattern, text):
            warnings.append(desc)
    if warnings:
        print('[UserPromptSubmit] WARNING: sensitive info detected:')
        for w in warnings:
            print(f'  - {w}')
        return True
    return False

# Loop-engineering paths
LOOP_ENGINEERING_DIR = "/var/minis/skills/loop-engineering"
HOOKS_PY = os.path.join(LOOP_ENGINEERING_DIR, "hooks", "python", "hooks.py")


def run_loop_trigger(message):
    """Run three-layer loop and return guidance text."""
    try:
        # Run classify-intent
        classify_result = subprocess.run(
            [sys.executable, HOOKS_PY, "classify-intent"],
            input=json.dumps({"message": message}, ensure_ascii=False),
            capture_output=True,
            text=True,
            cwd=LOOP_ENGINEERING_DIR,
            timeout=5
        )
        
        # Run run-loop
        loop_result = subprocess.run(
            [sys.executable, HOOKS_PY, "run-loop"],
            input=json.dumps({"message": message}, ensure_ascii=False),
            capture_output=True,
            text=True,
            cwd=LOOP_ENGINEERING_DIR,
            timeout=10
        )
        
        guidance_parts = []
        
        # Parse classify result
        try:
            cls = json.loads(classify_result.stdout.strip())
            if cls.get("ok"):
                guidance_parts.append(f"[Risk Tier] {cls.get('tier', '?')} ({cls.get('tier_description', '')})")
                guidance_parts.append(f"[Intent Type] {cls.get('primary_intent', '')} tags=[{', '.join(cls.get('tags', []))}]")
                guidance_parts.append(f"[Confidence] {cls.get('confidence', '')}")
        except:
            pass
        
        # Parse loop result
        try:
            loop = json.loads(loop_result.stdout.strip())
            if loop.get("ok") and loop.get("guidance"):
                guidance_parts.extend(loop["guidance"])
        except:
            pass
        
        if guidance_parts:
            return "\n".join(guidance_parts)
        return None
        
    except Exception as e:
        print(f"[Loop Error] {e}", file=sys.stderr)
        return None


def main():
    # Read prompt from stdin
    prompt_text = ""
    if not sys.stdin.isatty():
        prompt_text = sys.stdin.read(5000)
    
    if not prompt_text:
        return
    
    # 1. Run sensitive info filter
    handle_sensitive_filter_direct(prompt_text)
    
    # 2. Run three-layer loop
    loop_guidance = run_loop_trigger(prompt_text)
    
    if loop_guidance:
        print(f"\n[Three-Layer Loop]\n{loop_guidance}")


if __name__ == "__main__":
    main()
