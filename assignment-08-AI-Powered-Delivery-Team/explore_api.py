#!/usr/bin/env python
"""Explore AutoGen API structure."""

from autogen_agentchat.teams import SelectorGroupChat
from autogen_agentchat.agents import AssistantAgent
import inspect

# Check SelectorGroupChat signature
print("="*70)
print("SelectorGroupChat.__init__ signature:")
print("="*70)
sig = inspect.signature(SelectorGroupChat.__init__)
print(sig)

# Get docstring
print("\n" + "="*70)
print("SelectorGroupChat docstring:")
print("="*70)
print(SelectorGroupChat.__doc__)

# Check available methods
print("\n" + "="*70)
print("SelectorGroupChat public methods:")
print("="*70)
methods = [m for m in dir(SelectorGroupChat) if not m.startswith('_') and callable(getattr(SelectorGroupChat, m))]
print(methods)

# Check AssistantAgent
print("\n" + "="*70)
print("AssistantAgent.__init__ signature:")
print("="*70)
sig_aa = inspect.signature(AssistantAgent.__init__)
print(sig_aa)
