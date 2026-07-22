"""Test autogen_agentchat API structure."""

from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.teams import SelectorGroupChat
import inspect

# Check SelectorGroupChat signature
sig = inspect.signature(SelectorGroupChat.__init__)
print("SelectorGroupChat.__init__ parameters:")
for param_name, param in sig.parameters.items():
    annotation = param.annotation if param.annotation != inspect.Parameter.empty else "Any"
    print(f"  {param_name}: {annotation}")

print("\n" + "="*70)

# Check if there's a run method
if hasattr(SelectorGroupChat, 'run'):
    sig = inspect.signature(SelectorGroupChat.run)
    print("SelectorGroupChat.run parameters:")
    for param_name, param in sig.parameters.items():
        annotation = param.annotation if param.annotation != inspect.Parameter.empty else "Any"
        print(f"  {param_name}: {annotation}")
else:
    print("No 'run' method found")

print("\n" + "="*70)
# Check available methods
print("SelectorGroupChat methods:")
methods = [m for m in dir(SelectorGroupChat) if not m.startswith('_')]
for method in methods[:10]:
    print(f"  {method}")
