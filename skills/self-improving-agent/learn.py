#!/usr/bin/env python3
"""Self-improving agent learning engine.

Monitors hook logs, extracts failure patterns, and updates routing rules.
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime

HOOK_LOG = "/var/minis/offloads/hook_log.jsonl"
IMPROVEMENT_LOG = "/var/minis/shared/improvement_log.jsonl"
LEARNED_INTENTS = "/var/minis/shared/learned_intents.json"
STATE_FILE = "/var/minis/offloads/.loop_last_pos"

# 可配置的置信度阈值
CONFIDENCE_THRESHOLD = 0.5


def load_learned_intents():
    """加载已学习的意图，支持两种 key 格式。"""
    if os.path.exists(LEARNED_INTENTS):
        try:
            data = json.load(open(LEARNED_INTENTS))
            # 标准化：确保所有 value 都有必要字段
            for k, v in data.items():
                v.setdefault('confidence', 0.5)
                v.setdefault('count', 1)
                v.setdefault('examples', [])
                v.setdefault('last_seen', '')
                v.setdefault('suggested_skill', None)
            return data
        except:
            return {}
    return {}


def save_learned_intents(data):
    """保存意图库，按 intent 去重，保留最高置信度。"""
    # 按 intent 去重，保留最高置信度的版本
    by_intent = {}
    for k, v in data.items():
        intent = v.get('intent', k.split(':')[0] if ':' in k else k)
        if intent not in by_intent or v.get('confidence', 0) > by_intent[intent].get('confidence', 0):
            by_intent[intent] = v
    
    # 重新构建，使用 intent 作为 key
    normalized = {}
    for intent, v in by_intent.items():
        key = intent  # 使用简洁的 key
        normalized[key] = {
            "intent": intent,
            "examples": v.get('examples', [key]),
            "count": v.get('count', 1),
            "confidence": v.get('confidence', 0.5),
            "last_seen": v.get('last_seen', ''),
            "suggested_skill": v.get('suggested_skill')
        }
    
    os.makedirs(os.path.dirname(LEARNED_INTENTS), exist_ok=True)
    with open(LEARNED_INTENTS, 'w') as f:
        json.dump(normalized, f, indent=2, ensure_ascii=False)
    
    return normalized


def append_improvement(entry, seen=None):
    """追加改进记录，避免重复。

    Args:
        entry: 改进记录字典
        seen: 已见记录集合（用于批量追加时避免重复读取文件）
    """
    os.makedirs(os.path.dirname(IMPROVEMENT_LOG), exist_ok=True)

    # 生成去重 key
    record_key = (entry.get('type'), entry.get('intent', ''), entry.get('msg', '')[:30])

    # 检查是否已存在
    if seen is not None:
        if record_key in seen:
            return False
        seen.add(record_key)
    elif os.path.exists(IMPROVEMENT_LOG):
        with open(IMPROVEMENT_LOG) as f:
            for line in f:
                try:
                    d = json.loads(line)
                    key = (d.get('type'), d.get('intent', ''), d.get('msg', '')[:30])
                    if key == record_key:
                        return False
                except:
                    pass

    with open(IMPROVEMENT_LOG, 'a') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return True


def analyze_hooks():
    """Read hook_log.jsonl and extract learning signals."""
    if not os.path.exists(HOOK_LOG):
        return []
    
    entries = []
    with open(HOOK_LOG) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except:
                pass
    return entries


def extract_patterns(entries, learned):
    """Extract failure patterns and low-confidence intents."""
    improvements = []
    
    for entry in entries:
        ts = entry.get('ts', '')
        cls = entry.get('classify', {})
        loop = entry.get('loop', {})
        msg = entry.get('msg', '')
        
        # Low confidence intent
        conf = cls.get('confidence', 1.0)
        if isinstance(conf, (int, float)) and conf < CONFIDENCE_THRESHOLD:
            intent = cls.get('primary_intent', 'unknown')
            
            # 检查是否已学习过此意图
            existing = None
            for k, v in learned.items():
                if v.get('intent') == intent:
                    existing = v
                    break
            
            if existing is None:
                # 新意图，添加学习记录
                learned[intent] = {
                    "intent": intent,
                    "examples": [msg],
                    "count": 1,
                    "confidence": conf,
                    "last_seen": ts,
                    "suggested_skill": None
                }
                improvements.append({
                    "type": "low_confidence_intent",
                    "intent": intent,
                    "msg": msg,
                    "confidence": conf,
                    "ts": ts
                })
            else:
                # 已有意图，更新 count 和 examples
                existing['count'] = existing.get('count', 0) + 1
                existing['examples'].append(msg)
                existing['last_seen'] = ts
                improvements.append({
                    "type": "intent_count_update",
                    "intent": intent,
                    "count": existing['count'],
                    "ts": ts
                })
        
        # Loop matched but skill unknown
        if loop.get('matched') and not loop.get('skill'):
            guidance = loop.get('guidance', [])
            improvements.append({
                "type": "unmapped_route",
                "intent": cls.get('primary_intent', 'unknown'),
                "msg": msg,
                "guidance": guidance,
                "ts": ts
            })
            # 自动关联 suggested_skill（如果有 guidance）
            if guidance and cls.get('primary_intent'):
                intent = cls.get('primary_intent')
                for k, v in learned.items():
                    if v.get('intent') == intent:
                        v['suggested_skill'] = guidance[0] if guidance else None
                        break
    
    return improvements, learned


def run_full_learning():
    """Run full learning cycle."""
    entries = analyze_hooks()
    if not entries:
        result = {"ok": True, "learned": 0, "reason": "no hook data"}
        print(json.dumps(result, ensure_ascii=False))
        return result
    
    learned = load_learned_intents()
    improvements, learned = extract_patterns(entries, learned)
    learned = save_learned_intents(learned)
    
    # 批量追加，使用 seen 集合避免重复读取文件
    seen = set()
    new_improvements = 0
    for imp in improvements:
        if append_improvement(imp, seen=seen):
            new_improvements += 1
    
    result = {
        "ok": True,
        "total_events": len(entries),
        "new_improvements": new_improvements,
        "total_learned_intents": len(learned),
        "avg_confidence": sum(v.get('confidence', 0) for v in learned.values()) / len(learned) if learned else 0,
        "sample": improvements[:3] if improvements else []
    }
    
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    run_full_learning()
