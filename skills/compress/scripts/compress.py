#!/usr/bin/env python3
"""Compress text using contextcram or simple fallback."""
import sys
import argparse
import json

def compress_with_contextcram(text, ratio=0.5):
    """Use contextcram for compression."""
    try:
        from contextcram import Packer
        packer = Packer(model="gpt-4o")
        result = packer.add(text).fit()
        # Calculate target budget based on ratio
        target_budget = int(result.budget * ratio)
        if target_budget < 10:
            return text, "contextcram"  # Too short to compress
        # Fit again with smaller budget
        result2 = packer.add(text).fit(budget=target_budget)
        return result2.text, "contextcram"
    except Exception as e:
        return None, str(e)

def compress_simple(text, ratio=0.5):
    """Simple sentence-level compression with better quality."""
    import re

    # Split by sentences (Chinese/English)
    sentences = re.split(r'([。！？\n]+)', text)

    # Reconstruct sentence list
    sent_list = []
    for i in range(0, len(sentences)-1, 2):
        sent_list.append(sentences[i] + (sentences[i+1] if i+1 < len(sentences) else ''))

    # Handle single sentence without punctuation
    if not sent_list and text.strip():
        sent_list = [text.strip()]

    sent_list = [s.strip() for s in sent_list if s.strip()]

    if len(sent_list) <= 1:
        # Single sentence: truncate to target length
        content = sent_list[0] if sent_list else text
        target_len = max(1, int(len(content) * ratio))
        return content[:target_len] + "..." if target_len < len(content) else content, "simple"

    # Use sliding split: keep first 40% and last 60% of selected sentences
    target_len = max(1, int(len(sent_list) * ratio))
    head_count = max(1, int(target_len * 0.4))
    tail_count = target_len - head_count
    if tail_count > 0:
        selected = sent_list[:head_count] + sent_list[-tail_count:]
    else:
        selected = sent_list[:head_count]

    # Add ellipsis if truncated
    if target_len < len(sent_list):
        if selected:
            selected[-1] = selected[-1] + "..."

    return ' '.join(selected), "simple"

def main():
    parser = argparse.ArgumentParser(description="Compress text")
    parser.add_argument("input", nargs="?", help="Input file (stdin if not provided)")
    parser.add_argument("--percent", type=int, default=50, help="Target compression percentage (0-100)")
    parser.add_argument("--output", "-o", help="Output file")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--method", choices=["simple"], default="simple", help="Compression method")
    args = parser.parse_args()

    # Read input
    try:
        if args.input:
            with open(args.input, "r", encoding="utf-8") as f:
                text = f.read()
        else:
            # Read from stdin with timeout handling
            if False:  # sys.stdin.isatty()                # Interactive mode - read line by line
                text = ""
                for line in sys.stdin:
                    text += line
                    if len(text) > 10000:  # Safety limit
                        break
            else:
                # Piped input - read all
                text = sys.stdin.read()
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"read error: {e}"}))
        sys.exit(1)

    if not text.strip():
        print(json.dumps({"ok": False, "error": "empty input"}))
        sys.exit(1)

    ratio = args.percent / 100
    
    # Try contextcram first, fall back to simple
    compressed = None
    method = None
    
    if args.method == "auto":
        try:
            import contextcram
            crammer = contextcram.ContextCram()
            compressed = crammer.compress(text, ratio=ratio)
            method = "contextcram"
        except Exception as e:
            print(f"Warning: contextcram failed: {e}", file=sys.stderr)
            compressed, method = compress_simple(text, ratio)
    else:
        compressed, method = compress_simple(text, ratio)

    if not compressed:
        print(json.dumps({"ok": False, "error": "compression failed"}))
        sys.exit(1)

    # Output
    if args.json:
        result = {
            "ok": True,
            "method": method,
            "original_length": len(text),
            "compressed_length": len(compressed),
            "compression_ratio": round(len(compressed) / len(text) * 100, 1) if text else 0,
            "compressed": compressed,
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(compressed)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(compressed)

if __name__ == "__main__":
    main()
