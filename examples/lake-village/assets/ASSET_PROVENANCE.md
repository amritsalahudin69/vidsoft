# Asset provenance

`hallstatt.jpg` is **“Hallstatt, Austria”** by Kevin Poh, sourced from
[Flickr photo 7304274822](https://www.flickr.com/photos/7679455@N03/7304274822).
The source page displays **CC BY 2.0**
([license](https://creativecommons.org/licenses/by/2.0/)). The image is used
as an adapted, cropped and color-treated photographic environment layer.

`shikara-source.jpg` is **“Kashmir Shikara”** by BOMBMAN, sourced from
[Flickr photo 10434880854](https://www.flickr.com/photos/99622129@N00/10434880854).
The source page displays **CC BY 2.0**
([license](https://creativecommons.org/licenses/by/2.0/)). The visible boat
and occupants are cropped and polygon-masked into `boat-cutout.png`, resized
and animated as a small moving foreground object. Reflections and the source
background are not included in the cutout.

Generated derivatives (`lake-background.png`, `lake-mask.png`,
`mist-field.png`, `fog-wisp.png`, `leaf-sprite.png`, and `boat-cutout.png`) are
reproducible with `prepare_assets.py`. The derivatives retain attribution to
the source photographers and the CC BY 2.0 license links. These are licensed
source photographs, not historical VIDSOFT environments or frames.

Both original Flickr pages were checked on 2026-12-24 and displayed a link to
CC BY 2.0. The archive includes the source images and derivatives; the file
hashes are listed in `MANIFEST.sha256`. No license is asserted for VIDSOFT
source code.
