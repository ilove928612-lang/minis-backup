#!/usr/bin/env python3
"""Stop handler: cleanup on agent stop"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from hooks import handle_stop

handle_stop()
