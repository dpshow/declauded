"""Whisper com tempo por palavra sobre a música. Grava _src/whisper.json."""
import json, sys, whisper
m = whisper.load_model("large-v3-turbo")
r = m.transcribe("_src/voz16k.wav", language="en", word_timestamps=True,
                 condition_on_previous_text=False,
                 initial_prompt="Ho! Ho! What the Claude?! Deck the halls. The Dog and Pony Show. Mistletoe. DeClauded.")
words = [[w["word"].strip(), round(w["start"], 2), round(w["end"], 2)]
         for s in r["segments"] for w in s.get("words", [])]
json.dump({"text": r["text"], "words": words}, open("_src/whisper.json", "w"), indent=0)
print(len(words), "palavras")
