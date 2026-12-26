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
| Controller | Left stick or D-pad | Bottom or right button | Left button swaps, top button shouts "Freeze!", Start or + pauses |

Tap act to grab, drop or pack. Hold it to dress, feed, sunscreen or mop. Tap it while moving to toss an item.

M turns the music on or off.

If a kid does not reach the toilet in time, they leave a puddle. Somebody has to mop it up, with empty hands, before the family can leave.

### At the beach

Collect starfish and fix whatever you skipped at home. In between:

- **Boogie boarding:** tap act to grab a board, and again beside a kid to take them along. Paddle out and tap act just as a wave reaches you, then steer into the starfish on the way in. Good timing, a longer ride and a kid on board all score more.
- **Sand castles:** hold act at the wet sand to dig, then at the flag to build. Four loads finish a castle, and there is room for three. Kids nearby help you build. Digging is slower if the bucket was on your list and you left it at home.

### Controllers

Pair the controller in your device's Bluetooth settings (USB works too), then press any button on the game's page to join. Xbox, PlayStation, Switch Pro and Joy-Con controllers are recognised, and the game shows their own button names. A single Joy-Con is held sideways. Either of two controllers can play solo; in co-op the first to join is Coral and the second is Blue, and the keyboard still works alongside.

### Learning to play

"Show me how" on the menu is a practice morning with no clock. The Helper, in the menu and the pause screen, points to the next useful job during a real game. It starts on for new players.

## Development

The whole game is `site/index.html`, with no build step. Open it in a browser to play.

Bots play ten solo rounds, follow the walkthrough and the helper's advice to the end, and check the beach games, co-op, phone, controllers and music:

```sh
pip install -r tests/requirements.txt
playwright install chromium
python tests/playtest.py
python tests/playtest.py controllers music   # only these
```

CI runs the same check on every pull request and on every push to `main`. When it passes on `main`, the site is published to GitHub Pages.
