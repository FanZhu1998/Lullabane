# Writes down what every file weighs, so that the loading line can be honest: js/sizes.js. The last thing to run
import json, os

GAME = os.path.abspath(os.environ.get('GAME') or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sizes = {
    f'{folder}/{file}': os.path.getsize(f'{GAME}/{folder}/{file}')
    for folder in ('data', 'tex', 'snd')
    for file in sorted(os.listdir(f'{GAME}/{folder}'))
}
with open(GAME + '/js/sizes.js', 'w') as out:
    out.write(
        '// What each file weighs, for an honest progress line. workshop/sizes.py writes it.\nexport const SIZES = ' +
        json.dumps(sizes, indent=1) + ';\n')
print(len(sizes), 'files,', round(sum(sizes.values()) / 1e6, 1), 'MB')
