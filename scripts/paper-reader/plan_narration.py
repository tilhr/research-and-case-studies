"""Plan cache misses without loading the speech model."""
import os
from build_field import plan_narration
from build_reader import PAPERS, parse, read_source, revision

rev = revision()
_, tracks, missing = plan_narration(PAPERS, lambda p: parse(read_source(p, rev)))
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
    print('needs_render=' + ('true' if missing else 'false'), file=output)
print(f'Narration plan: {len(tracks)} verified, {len(missing)} to render.')
