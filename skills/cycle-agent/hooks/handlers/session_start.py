#!/usr/bin/env python3
"""SessionStart handler: load context and preferences"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from hooks import handle_session_start

handle_session_start()
