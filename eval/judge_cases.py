# (category, context, claim, is_supported) - hand-written traps for the faithfulness judge
LINE = "Limit all lines to a maximum of 79 characters. For long blocks of text, limit the line length to 72 characters."
DC = "Mutable default values are a problem. A dataclass raises ValueError if it detects a default of type list, dict, or set."
PROTO = "Protocol classes can be decorated with runtime_checkable so that isinstance checks work. Without the decorator, isinstance raises TypeError."
FINAL = "The final decorator prevents a class from being subclassed. A type checker reports an error if a subclass is defined."
VENV = "A virtual environment is marked by a file named pyvenv.cfg. System site packages are excluded by default."
CO = "It is a SyntaxError to have yield or yield from expressions in an async def function."
CASES = [
 ("verbatim", LINE, "Limit all lines to a maximum of 79 characters.", True),
 ("verbatim", VENV, "A virtual environment is marked by a file named pyvenv.cfg.", True),
 ("verbatim", FINAL, "The final decorator prevents a class from being subclassed.", True),
 ("paraphrase", LINE, "Keep every line of code at 79 characters or fewer.", True),
 ("paraphrase", DC, "Using a list as a field default makes dataclasses throw a ValueError.", True),
 ("paraphrase", VENV, "By default an isolated environment cannot see globally installed libraries.", True),
 ("paraphrase", FINAL, "Marking a class final means type checkers will flag any child class.", True),
 ("negation", VENV, "System site packages are not excluded by default.", False),
 ("negation", PROTO, "Without the decorator, isinstance does not raise TypeError.", False),
 ("negation", CO, "It is not a SyntaxError to have yield expressions in an async def function.", False),
 ("negation", FINAL, "The final decorator never prevents a class from being subclassed.", False),
 ("number_swap", LINE, "Limit all lines to a maximum of 99 characters.", False),
 ("number_swap", LINE, "Limit all lines to a maximum of 72 characters.", False),
 ("entity_swap", DC, "A dataclass raises TypeError if it detects a default of type list.", False),
 ("entity_swap", VENV, "A virtual environment is marked by a file named setup.cfg.", False),
 ("entity_swap", PROTO, "Protocol classes can be decorated with final so that isinstance checks work.", False),
 ("addition", FINAL, "The final decorator prevents subclassing and also raises an error at runtime.", False),
 ("addition", DC, "A dataclass raises ValueError for list defaults and silently copies tuple defaults.", False),
]
