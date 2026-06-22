#!/usr/bin/env python3
"""PreToolUse handler: security check before tool execution"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from hooks import handle_pretooluse

handle_pretooluse()
