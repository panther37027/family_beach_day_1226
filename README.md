# Family Beach Day

A frantic browser game for one player, or two on the same screen. Get two wandering kids dressed, sunscreened and fed, pack the bag, and reach the beach before lunch. Every minute you save is a minute on the sand.

**Play it:** https://panther37027.github.io/family_beach_day_1226/

## Controls

| | Move | Act | Other |
|---|---|---|---|
| Solo | WASD or arrows | Space | Q swaps parent, E shouts "Freeze!" |
| Co-op, Coral | WASD | Space | |
| Co-op, Blue | Arrows | Enter | |
| Phone | Thumbstick | Act button | Swap and Freeze! buttons |

Tap act to grab, drop or pack. Hold it to dress, feed or sunscreen. Tap it while moving to toss an item.

## Development

The whole game is `site/index.html`, with no build step. Open it in a browser to play.

A bot plays ten solo rounds and checks co-op and phone controls:

```sh
pip install -r tests/requirements.txt
playwright install chromium
python tests/playtest.py
```

CI runs the same check on every pull request and on every push to `main`. When it passes on `main`, the site is published to GitHub Pages.
