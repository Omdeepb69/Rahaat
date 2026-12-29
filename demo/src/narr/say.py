"""Narration, one phrase at a time, placed at the times the captions appear.

Runs offline with Kokoro (open weights). Usage: say.py [voice]. Writes narr/voice.wav.
"""
import re
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

END = 57.2
VOICE = sys.argv[1] if len(sys.argv) > 1 else "af_heart"
# start, latest end, text
LINES = [
    (0.5, 4.1, "When the water rises, nobody calls for help in perfect English."),
    (4.2, 7.6, "They call in Malayalam, in Tamil, in Bengali."),
    (7.7, 9.3, "And every minute counts."),
    (9.6, 10.9, "This is RAAHAT."),
    (11.0, 15.7, "Anyone can report an emergency, in their own language, straight from a browser."),
    (16.0, 23.4, "It asks one short question at a time, and picks out the place, the people, and the danger."),
    (24.2, 25.95, "Underneath is the Sarvam stack."),
    (26.05, 27.15, "SAARAS listens."),
    (27.2, 29.2, "BULBUL asks the next question."),
    (29.25, 32.1, "Sarvam Translate gives the control room English."),
    (32.2, 34.9, "And Sarvam one oh five B pulls out the facts,"),
    (35.0, 38.0, "kept only when the caller's own words back them up."),
    (38.4, 44.1, "The report lands live on the right district's board, with the whole conversation attached."),
    (44.5, 46.75, "RAAHAT suggests which team to send,"),
    (46.8, 47.8, "and shows why."),
    (47.85, 50.9, "A person always makes the decision."),
    (51.7, 54.0, "RAAHAT. Help, in every language."),
    (54.2, 56.0, "Built with Sarvam."),
]
SAY = {"RAAHAT": "ɹˈɑːhət", "SAARAS": "sˈɑːɹəs", "BULBUL": "bˈʊlbʊl", "Sarvam": "sˈɑːɹvəm", "Malayalam": "mˌʌləjˈɑːləm"}

kokoro = Kokoro("kk/model.onnx", "kk/voices.bin")


def phonemes(text: str) -> str:
    out = ""
    for part in re.split("(" + "|".join(SAY) + ")", text):
        if part in SAY:
            out += SAY[part]
        elif re.search(r"\w", part):
            lead, body, tail = re.match(r"^(\s*)(.*?)(\s*)$", part, re.S).groups()
            out += lead + kokoro.tokenizer.phonemize(body, "en-us") + tail
        else:
            out += part
    return out


def speak(text: str, speed: float) -> tuple[np.ndarray, int]:
    audio, rate = kokoro.create(phonemes(text), voice=VOICE, speed=speed, is_phonemes=True)
    loud = np.where(np.abs(audio) > 0.008)[0]
    audio = audio[max(0, loud[0] - 480): loud[-1] + 1900].copy()
    fade = np.linspace(1, 0, 900)
    audio[-900:] *= fade
    return audio, rate


track = None
for start, end, text in LINES:
    speed = 0.96
    audio, rate = speak(text, speed)
    room = end - start
    if len(audio) / rate > room:
        speed = min(1.25, speed * len(audio) / rate / room * 1.01)
        audio, rate = speak(text, speed)
    if track is None:
        track = np.zeros(int(END * rate))
    at = int(start * rate)
    track[at: at + len(audio)] += audio[: len(track) - at]
    print(f"{start:5.2f} {len(audio) / rate:4.2f}/{room:4.2f}s speed {speed:.2f}{'  OVER' if len(audio) / rate > room + .1 else ''}  {text}")
sf.write("narr/voice.wav", track, rate)
