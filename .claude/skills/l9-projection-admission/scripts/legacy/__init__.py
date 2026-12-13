"""Legacy admission grammar: releases at or below the cutover (v3.56.0) only.

FND-L7 W4 (delta §5): the decision-prose grammar and the hand-written l9.selector mirror live
here and nowhere else in the skill's scripts. Successor admission (above the cutover) is
decided by admission_runtime.py from the AdmissionDecisionPacket and reads no prose; the
selector semantics are the compiler's (l9_semantic_compiler.mechanics). Historical admissions
are verified by the frozen reader pinned in admission_runtime.LEGACY_READER_PIN, whose bytes
come from git, not from this directory.

Frozen: no new grammar is added here. T8 (tests/runtime) fails if any of it reappears outside.
"""
