# PhysReel 3 · allat for ONE mark 😭🙏🥀

[Watch or download the full V3 reel](https://thepeeps191.github.io/physreel3/)

A fictional Rocky Mountain Junior Science Contest problem. The master is a 25-second 1080 × 1920, 60 fps H.264 MP4 with 48 kHz stereo AAC audio. The first frame is a flash-forward to the completed apparatus. The obvious answer from the opening returns in four versions, each off by a fraction of a newton.

## Rebuild on macOS

Install the Xcode Command Line Tools for Swift, plus FFmpeg, Tectonic and uv. Run these commands from the repository root.

```sh
cd _source
uv venv --python 3.12
uv pip install -r requirements.txt
bash build.sh
```

This uses the Mac's system fonts, emoji and General MIDI bank. The first TeX run can download dependencies. The build writes the master, ending preview, cover and contact sheet under `_source/`. GitHub Pages skips this directory. To publish a new render, copy the master and cover to the repository root and update the file size in `index.html`. To preview the storyboard after building, run `.venv/bin/python src/render.py` and open `out/test.jpg`.

## Timing and mechanics

- 0–4.2 s. A glimpse of the completed machine, a 2 kg mass and an ideal counterweight.
- 4.2–10.2 s. Add an inclined plane, a spring-supported pulley, a trolley and a second hinged incline. A pressure gauge follows the gas spring.
- 10.2–15.6 s. The tank drains onto the turbine. A crank rocks the rail while a belt turns the generator. The moving magnet and circuit exchange motion and current.
- 15.6–20.4 s. A laser shines through a diffraction grating onto a position sensor. Its mount becomes a double pendulum, and the sensor controls the flow. A rush of equations gives way to a constrained dynamics matrix.
- 20.4–25 s. The last decimal changes four times, NO CALCULATORS hits on the beat and the sheet follows the tray into the throw.

The motion in `src/physics.py` uses a 240 Hz stylized model with driven oscillators, a geometric string constraint, a two-link pendulum and an RLC circuit. Spring drives, stops, gear details and fluid jets are staged for the joke. The typeset equations illustrate the topics and are not a numerical solution of the complete apparatus. The plate layout, camera, reaction timing and final 60 fps render are in `src/render.py`.

## Credits

Music is a new arrangement of Offenbach’s *Galop infernal* from *Orpheus in the Underworld*. [Melody reference](https://abcnotation.com/tunePage?a=trillian.mit.edu%2F~jc%2Fmusic%2Fabc%2Fclassical%2FOffenbach_Jacques%2FGalop%2F0000). The sound bank is sampled locally by `src/notes.swift`. The mix reuses the meme effects from PhysReel 2 and adds synthesized sound for the mechanisms, answer reveal, stamp and explosion.

The first reaction is a single frame in `assets/shoulder.png`. The [second reaction](https://i.giphy.com/media/eWeOcrI8HoazVKqwAv/giphy.mp4) is in `assets/its-over.mp4`. The first line appears at 18 seconds, with the green punchline revealed at 18.6 seconds in `src/render.py`. The ending uses a [30 fps version of the same throw](https://tenor.com/view/fanum-fanum-broccoli-explosio-brocolli-explosion-gif-4971793023541538491). Third-party media rights have not been independently cleared.
