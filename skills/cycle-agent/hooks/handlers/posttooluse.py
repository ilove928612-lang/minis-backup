#!/usr/bin/env python3
"""PostToolUse handler: log execution results"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from hooks import handle_posttooluse

handle_posttooluse()
