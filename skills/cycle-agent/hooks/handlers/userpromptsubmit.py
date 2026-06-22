#!/usr/bin/env python3
"""UserPromptSubmit handler: filter sensitive info from prompts"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from hooks import handle_user_prompt_submit

handle_user_prompt_submit()
