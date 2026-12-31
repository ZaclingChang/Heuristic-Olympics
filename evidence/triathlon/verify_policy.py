from stride import *
from assemble import export
assert export(Path('../swimming/v3.py').read_text(),0.)==Path('relay3.py').read_text()
assert emit(json.loads(Path('robust.jsonl').read_text().splitlines()[-1])[0][1])==Path('../../controllers/triathlon.py').read_text()
print('Matched frozen triathlon program')
