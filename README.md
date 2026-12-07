# Astral Age Sprint — One Minute of Star Magic

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/janiyabautista613/astral-age-sprint-one-minute/rank.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/janiyabautista613/astral-age-sprint-one-minute/reward.svg)](https://make.fun/competitions/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 62-second vertical pilot (1080×1920) for an 80s New Age space magic fantasy
series — made end to end by this program, with original characters, visuals
and sound. Nothing borrowed: every frame is drawn procedurally and every note
is synthesized.

## The video

A hooded traveller crosses a neon cosmos in eight shots: a ringed planet
rises over a ridge, a chrome tetrahedron turns in a nebula, a crystal wakes
inside a glowing sigil, a portal gate opens, a cavern of light hums, a spell
is cast beneath a golden sigil, a chrome temple waits under twin moons — and
the traveller is still standing under the stars when the title returns.

- `video.mp4` — the entry video: H.264 + AAC, 1080×1920, 62 s
- `keyframes.jpg` — the 8-still sheet the judge sees, made from `video.mp4`
  with the exact ffmpeg commands in the competition rules
- `generate_video.py` — the program that made the video (Pillow/numpy scene
  renderer, ffmpeg motion + crossfades, synthesized synth-pad soundtrack)
- `main.py` — the grader entry point: copies `keyframes.jpg` to
  `$MAKEFUN_OUTPUT_DIR/entry.png` (standard library only) and prints its path

## Rebuild

```sh
python3 generate_video.py   # writes scenes/, audio.wav, video.mp4
```

Then regenerate the sheet with the commands from the competition rules.
