# Voice-learning loop

When the creator edits a script in the Studio, the writer's version is kept once as `script.original.md` (Decision 42).

1. If `script.original.md` exists and differs from `script.md`, compare the two beat by beat.
2. Pick out patterns the creator repeated, not one-off fixes: words they cut, words they added, sentence length, how they open and close, hype they removed.
3. Write 1 to 5 suggested tone rules in plain words, each with one example from the edit. For example: "Prefers 'let me show you' to 'in this video we will'."
4. Show them to the creator and ask. Only after a yes, add them to `style-pack.md` in the profile folder (create it if needed). Never change `profile.yaml` or the profile without a yes.
5. Don't compare again for the same pair of files. If the suggestions were declined, note that in `style-pack.md` under "Declined" so the same rule isn't offered twice.

## Standing notes

For feedback the creator gives in chat or as a comment on the script card, not by editing.

1. Write each point in `<project>/feedback.md`, one dated line in plain words. For example: "2027-01-05: don't start with a question".
2. Before you add a line, look in `feedback.md` of this and the other recent projects (and under "Declined" in `style-pack.md`) for the same point.
3. The **second** time they make the same point, offer to keep it: "You've asked for this twice. Shall I always do it?" Show the note as you'd save it.
4. Only after a yes, add it to `style-pack.md` under "Standing notes". After a no, put it under "Declined" and don't offer it again.
5. A note that is really a word they dislike belongs in `words_to_avoid` in the profile. Offer that instead, also only after a yes.
6. If a new request goes against a standing note, follow the request and ask whether the note should change.
