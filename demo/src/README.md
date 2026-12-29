# Demo video source

Builds `demo/raahat-sarvam-demo.mp4`. Footage, voices and fonts are not stored here.

1. Run the API, worker and web app against an empty throwaway database with
   `PUBLIC_INTAKE_ENABLED=true` (API on 8099, web on 5199). Provision Kerala
   accounts with `raahat.cli provision-accounts --states 32 > acc.csv`.
2. `rec/`: `npm install`, add a 5 s silent `silence.wav`, run
   `node seed.mjs seed`, register the rescue boats, then
   `node record.mjs ../take2`. This types real answers into the call page and
   records the control room board.
3. `python cards.py` finds the panels in the call footage.
4. `narr/say.py` makes the narration with Kokoro (local, open weights, voice
   `af_heart`; it is not Bulbul), one phrase at a time at the caption times, from
   `kk/model.onnx` and `kk/voices.bin`; `music.py` makes the backing track.
5. `comp/`: `npm install`, `python data.py`, then
   `node render.mjs 0 1716 ../video.mp4`.
6. `remix.sh video.mp4 music.wav narr/voice.wav out.mp4` places the narration, ducks the
   music under it and sets the loudness.

The recording has no Sarvam key: answers are typed and facts come from the
built-in rules. The "Sarvam stack" scene is a diagram.
