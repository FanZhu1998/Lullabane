# Where things are. Set GAME to another folder to try the scripts without touching the game.
import os

ART = os.path.dirname(os.path.abspath(__file__))
WORKSHOP = os.path.dirname(ART)
GAME = os.path.abspath(os.environ.get('GAME') or os.path.dirname(WORKSHOP))
MADE = os.path.abspath(os.environ.get('MADE') or os.path.join(WORKSHOP, 'made'))  # half-made pieces
DOWNLOADS = os.path.abspath(os.environ.get('DOWNLOADS') or os.path.join(WORKSHOP, 'downloads'))  # fetch.sh fills it
for folder in (GAME + '/data', GAME + '/tex', GAME + '/img', MADE + '/surfaces'):
    os.makedirs(folder, exist_ok=True)
