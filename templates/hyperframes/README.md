# Motion-graphics templates

Seven HyperFrames templates. Each one reads your colours, fonts and logo from the profile's `brand.json`, works in landscape (16:9) and portrait (9:16), and keeps text inside the platform safe areas.

Creators don't run these by hand: the stage skills call `bin/render-template` for you. The details below are for people building on ShotLane.

| Template | Use it for | Text inputs | Output |
|---|---|---|---|
| `title-card` | Opening card | `title`, `subtitle` | Full frame, 4 s |
| `lower-third` | Name and role under a speaker | `name`, `role` | See-through overlay, 5 s |
| `step-callout` | Numbered step badge | `step`, `label` | See-through overlay, 4 s |
| `before-after` | Split-screen comparison | `before_label`, `after_label`, optional pictures `before_image`, `after_image` | Full frame, 6 s |
| `outro-cta` | Closing card with a call to action | `headline`, `cta`, `handle` | Full frame, 5 s |
| `thumbnail` | Thumbnail still | `title`, `tag`, optional picture `background_image` | One frame |
| `word-captions` | Word-by-word captions with the spoken word highlighted | the `.json` from `transcribe` (`--words`) | See-through overlay, as long as the speech |

Empty inputs are hidden. Pictures are full file paths.

## Render one

```
bin/render-template title-card out.png --brand profiles/tech-demo/brand.json --inputs templates/hyperframes/samples/sample-inputs.json
bin/render-template word-captions captions.mov --words work/captions/clip.json --brand brand.json --portrait
```

- A `.png` output is a still taken when everything is on screen (`--at` picks the moment). Stills can be any size (`--size 1280x720`).
- Video output is `.mp4` for full-frame templates and `.mov` (ProRes with a see-through background) for the overlays. Videos can be any size (checked from 640x360 up); the default is 1920x1080 (`--portrait` gives 1080x1920).
- `bin/thumbnail <project>` makes the 1280x720 and 1080x1920 thumbnails for a project.

## Brand

`brand.json` sets `colors` (primary, secondary, background, text, accent), `fonts` (heading, body) and `logo_path`. Empty fields fall back to a neutral grey look, so a template always renders. The `tech-demo` example profile uses a blue palette.

Fonts: Inter (SIL Open Font License, files and licence in `_shared/fonts/`) is built in. Any font installed on the Mac also works by name. Add open-licence fonts to `_shared/fonts/` with their licence file, and an entry in `LICENSES.md`. The built-in Inter files cover Latin letters only.

## How it works

`render-template` copies a template and `_shared/` into a temporary folder, fills in the size, brand and text, copies in the animation library (GSAP, installed by `/setup`, not part of this repo), and calls the HyperFrames CLI. Templates must not load anything from the web: the selftest fails if one does. It uses a Chrome-type browser that is already installed, and HyperFrames' own usage reporting is switched off. Nothing is uploaded.

## Previews

`templates/hyperframes/make-previews.sh` makes a small GIF of each template in `previews/`. The GIFs are made on your own Mac and are gitignored.
