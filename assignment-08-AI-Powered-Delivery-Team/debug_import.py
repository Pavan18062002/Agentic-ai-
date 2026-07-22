import sys
import pkgutil
print('sys.executable=', sys.executable)
print('sys.path=', sys.path[:5])
modules = [m.name for m in pkgutil.iter_modules() if 'autogen' in m.name or 'pyautogen' in m.name]
print('autogen modules=', modules)
try:
    import autogen_agentchat
    print('autogen_agentchat imported', autogen_agentchat.__file__)
    submodules = sorted([m.name for m in pkgutil.iter_modules(autogen_agentchat.__path__)])
    print('autogen_agentchat submodules=', submodules)
    from autogen_agentchat.agents import AssistantAgent
    print('AssistantAgent available:', AssistantAgent)
except Exception as e:
    print('ERROR:', type(e).__name__, e)
