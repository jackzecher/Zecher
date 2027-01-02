"""Hand the whole-island counts of history islands (riv/whole/hist-NAME.json) to the scoreboard.  split.py NAME..."""
import json,os,sys
S=os.environ['COAST_WORK']+'/riv/whole/'
for n in sys.argv[1:]:
    q=json.load(open(S+f'hist-{n}.json'));json.dump(q['whole'],open(S+f'{n}.json','w'),indent=1);json.dump(q['gentle'],open(S+f'{n}-gentle.json','w'),indent=1)
