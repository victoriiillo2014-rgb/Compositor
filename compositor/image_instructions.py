"""Compatibilidad pública: las instrucciones se mantienen en tres módulos separados."""
from compositor.reality_rules import REALITY_RULES
from compositor.verification_rules import VERIFICATION_RULES
from compositor.generation_protocol import GENERATION_PROTOCOL

GENERAL_IMAGE_INSTRUCTIONS = GENERATION_PROTOCOL
TEXT1_VISUAL_INTEGRITY = "\n\n".join((REALITY_RULES, VERIFICATION_RULES))
