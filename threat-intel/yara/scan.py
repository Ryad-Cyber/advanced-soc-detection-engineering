import yara
from pathlib import Path

rules = yara.compile(filepath="threat-intel/yara/rules/soc.yar")

for file in Path("threat-intel/yara/samples").glob("*.txt"):
    matches = rules.match(str(file))
    print(f"{file.name}: {', '.join(m.rule for m in matches) or 'CLEAN'}")
