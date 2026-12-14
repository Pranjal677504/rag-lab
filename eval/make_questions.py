# (pep, question, evidence regex). Evidence is matched on whitespace-normalised, lower-cased text.
Q=[
("0008","What is the longest a line of code should be in the standard style?",r"limit all lines to a maximum of 79"),
("0008","In what order should groups of imports appear at the top of a module?",r"standard library imports"),
("0020","Which saying in Python's guiding aphorisms contrasts explicit with implicit?",r"explicit is better than implicit"),
("0257","What kind of quotes should surround a docstring?",r"triple double quotes"),
("0318","Which character was chosen to introduce a decorator, and what other languages' usage influenced it?",r"java"),
("0343","Which two special methods must an object provide to work with the with statement?",r"__enter__\(\)``.{0,40}__exit__|__enter__.{0,80}__exit__"),
("0380","What new expression lets a generator hand off part of its work to another generator?",r"yield from <expr>"),
("0405","What is the name of the file that marks a directory as a virtual environment?",r"pyvenv\.cfg"),
("0440","Which operator expresses a compatible release in a version specifier?",r"~="),
("0484","How can you tell a type checker to ignore errors on a particular line?",r"# type: ignore"),
("0492","Is it legal to use yield inside a coroutine declared with async def?",r"syntaxerror`` to have ``yield``|to have ``yield`` or ``yield from`` expressions in an ``async``"),
("0498","Can the expression part of an f-string contain a backslash?",r"backslashes may not (appear )?(inside|occur)"),
("0517","Which hook must a build backend implement to produce a wheel?",r"def build_wheel"),
("0518","What is the name of the file where a project declares its build requirements?",r"pyproject\.toml"),
("0518","Which table in the project configuration file lists what is needed to run the build?",r"\[build-system\]"),
("0526","Where are the annotations of module or class variables stored at runtime?",r"__annotations__"),
("0544","What decorator makes a protocol class usable with isinstance checks?",r"runtime_checkable"),
("0557","What happens if I give a dataclass field a list as its default value?",r"mutable default"),
("0557","Which method can you define to run extra initialisation after the generated constructor?",r"__post_init__"),
("0572","What is the nickname of the := operator?",r"walrus"),
("0585","Since this change, do I still need to import List from typing to annotate a list of strings?",r"list\[str\]"),
("0586","How do I say that a parameter only accepts a few specific values such as particular strings?",r"literal\["),
("0589","How do I declare that a dictionary's keys need not all be present?",r"total=false"),
("0591","How can I stop a class from being subclassed, as far as the type checker is concerned?",r"@final"),
("0593","How can I attach extra metadata to a type hint without changing its type?",r"annotated\["),
("0604","What is the shorter way to write Optional of int?",r"int \| none"),
("0612","What construct lets a decorator preserve the parameter types of the function it wraps?",r"paramspec"),
("0614","What restriction on decorator syntax was lifted?",r"any valid expression"),
("0621","Under which table is a project's core metadata such as name and version written?",r"\[project\]"),
("0634","What does the underscore do when used as a pattern in a match statement?",r"wildcard pattern"),
("0634","What is an 'if' condition attached to a case clause called?",r"guard"),
("0646","What new kind of type variable can stand for an arbitrary number of types?",r"typevartuple"),
("0654","What new syntax handles several exceptions that were raised together?",r"except\*"),
("0654","What is the built-in type that bundles multiple unrelated exceptions?",r"exceptiongroup"),
("0655","How can a single key in a typed dictionary be marked as optional to include?",r"notrequired\["),
("0257","Where should the summary line of a multi-line docstring go and what follows it?",r"followed by a blank line"),
("0008","What naming convention should class names use?",r"capwords"),
("0484","What should a function that never returns be annotated with?",r"noreturn"),
("0440","How is a pre-release such as a release candidate spelled in a version number?",r"rcn|\{a\|b\|rc\}"),
("0572","Can the walrus operator be used unparenthesized as a statement on its own line?",r"unparenthesized assignment expressions are prohibited"),
]
UNANSWERABLE=["How do I configure the garbage collector's generation thresholds?",
"What is the default port of the built-in HTTP server?","Which release removed the global interpreter lock by default?",
"How do I pin a dependency in a Poetry lock file?","What is the maximum recursion depth allowed by default?"]
import json,re,pathlib
bad=[]
with open("eval/questions.jsonl","w") as f:
    for i,(p,q,e) in enumerate(Q):
        t=" ".join(pathlib.Path(f"data/pep-{p}.rst").read_text().split()).lower()
        n=len(re.findall(e,t))
        if not n: bad.append((p,e))
        f.write(json.dumps({"id":f"q{i+1:02}","doc":f"pep-{p}","question":q,"evidence":e})+"\n")
    for i,q in enumerate(UNANSWERABLE):
        f.write(json.dumps({"id":f"u{i+1:02}","doc":None,"question":q,"evidence":None})+"\n")
print(len(Q),"missing:",bad)
