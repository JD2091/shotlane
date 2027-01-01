# Platform limits for `publish.md`

`check-post` counts all of this. Don't count by eye.

| Platform | ShotLane aims for | The platform's own limit |
|---|---|---|
| LinkedIn | at most 1,300 characters, a hook in the first 2 lines, at most 3 hashtags, no engagement bait ("comment YES"), one CTA | [3,000 characters](https://www.linkedin.com/help/linkedin/answer/a528176) |
| YouTube title | at most 60 characters | [100 characters, no `<` or `>`](https://developers.google.com/youtube/v3/docs/videos) |
| YouTube description | chapters, only if they fit the rules below | [5,000 characters, no `<` or `>`](https://developers.google.com/youtube/v3/docs/videos). [Over 60 hashtags in title and description, YouTube ignores all of them](https://support.google.com/youtube/answer/6390658?hl=en) |
| YouTube tags | | [500 characters in all](https://developers.google.com/youtube/v3/docs/videos), with the commas, plus 2 for each tag that has a space |
| Instagram | one CTA | [2,200 characters](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media), [5 hashtags](https://help.instagram.com/351460621611097/) |
| All | thumbnail text of 4 words or fewer, plus the rendered thumbnail. Alt text for each GIF. Names spelled as in the glossary. Nothing from the profile's compliance lists | |

All pages read on 2026-12-31. Platforms change these. If a creator says a platform refused a text, look at the page again.

- **Instagram hashtags:** the help page says 5, the page for developers still says 30. Creators post by hand, so 5 counts.
- **Emoji:** none of these pages says how an emoji is counted. `check-post` uses the highest usual way (one emoji is often 2, a family emoji 8), so it may count a few too many, never too few in the ways we know of. Letters in any language normally count as one each, and so does a separate vowel sign, as in Hindi.
- **"More":** about 125 characters is a common rule of thumb. No platform page we found confirms it, and it differs by phone. Put the point of the post first.

## YouTube chapters

[YouTube's rules](https://support.google.com/youtube/answer/9884579?hl=en): the first at 0:00, at least three, in order, each 10 seconds or longer. The beats of a 45-second reel are shorter than that, so **leave chapters out of a short video**. In a longer one, start from the script's beats and join the short ones ("0:00 The problem", not "0:00 Hook"): viewers read these names.
Take the times from the finished video (`captions/*.srt`), not from the script, because cut pauses move them. Check the last chapter's length yourself: `check-post` doesn't know how long the video is.

## Format of `publish.md`

Keep the platform names and the words Title, Description, Tags and characters in English, whatever language the text is in. `check-post` and the monthly review look for them.

````
## LinkedIn
```text
<the post, ready to paste>
```
<number> characters

## YouTube
### Title
```text
<title>
```
<number> characters
### Description
```text
<description>
```
<number> characters
### Tags
```text
<tag, tag, tag>
```
<number> characters

## Instagram
```text
<caption>
```
<number> characters

## Thumbnail text
<4 words or fewer>
````

The same platform in another language gets its own section: `## Instagram (Hindi)`.
