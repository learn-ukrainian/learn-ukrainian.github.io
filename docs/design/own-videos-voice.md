# Giving a film its voice

Start with the [facts table](../../site/scripts/videos-way-2/voice/facts.md). Give every sentence a row in both languages, the passage it comes from, the source behind it and its status. Mark disputed readings and assumptions. Say the condition aloud in each language. Reading a quotation and drawing a conclusion from it are separate lines.

Check Ukrainian forms with ВЕСУМ and stress against the matching ULIF paradigm. Put the accents in the [recording request](../../site/scripts/videos-way-2/voice/sophia-voices.json). Keep directions in the style fields, outside the words to read. Record one complete take per voice and language. Listen to the first Ukrainian take before requesting the rest.

Have a listener transcribe the audio without seeing the script. Compare every word, name and stress, including the first and last syllables. Listen for spoken directions and changes of speaker. Flag any doubt with its time. Recheck a retake against the same table.

Cut only in pauses. Move the picture and allow time for silent reading. For Saint Sophia, follow the [pauses in the cut list](../../site/scripts/videos-way-2/voice/narration.md). Level the voices to the same integrated loudness. Export one WAV per take from zero through the end, including silence. Keep recordings and movies outside Git.

Pass that WAV to [the renderer](own-videos-way-2.md) with `--voice`. It lowers the real effects by 4 dB. Check the mix, both layouts and the subtitles. Give the composer the film and `cues.md`. When the music returns, use the same voice track for scoring.
