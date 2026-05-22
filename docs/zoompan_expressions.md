# zoompan expression grammar

Reference for contributors working on `filter_graph.py`.

---

## The temp_scale_factor technique

ffmpeg's `zoompan` filter animates zoom and pan by moving a window over a
working canvas.  The window is `output_width / z` pixels wide and
`output_height / z` pixels tall.  When the source image equals the output
resolution, each pixel step in the pan expression maps to exactly one output
pixel.  At 1080p that produces visible judder — one-pixel hops at 30 fps are
noticeable, especially during slow pans.

The fix is to work at a higher internal resolution.  `still-motion` upscales
the source image to `output × temp_scale_factor` before passing it to
`zoompan`, then downscales the result back to output resolution.  With the
default factor of 4, a 1080p render runs the zoompan stage at 7680×4320 (8K).
Each output pixel corresponds to 4 zoompan pixels, so the smallest visible
motion step is 0.25 pixels — below the perceptual threshold at normal viewing
distances.

Values 4–8 are the practical range:

| `temp_scale_factor` | Working resolution (1080p base) | Memory cost |
| --- | --- | --- |
| 1 | 1920×1080 | baseline |
| 2 | 3840×2160 | ~4× |
| 4 | 7680×4320 | ~16× |
| 8 | 15360×8640 | ~64× |

The long edge is capped at 16384 pixels to stay within ffmpeg's filter limits.
When the cap is hit, `filter_graph._compute_working_resolution` scales back
both dimensions proportionally and logs a debug message.

---

## zoompan expression variables

Inside a `zoompan=` filter, ffmpeg evaluates the `z=`, `x=`, and `y=`
expressions once per output frame.  The available variables are:

| Variable | Meaning |
| --- | --- |
| `N` | Current output frame index, 0-based |
| `d` | Total number of output frames (`fps * duration`) |
| `iw` | Input (working canvas) width in pixels |
| `ih` | Input (working canvas) height in pixels |
| `ow` | Output width of the zoompan filter (= working width / z) |
| `oh` | Output height of the zoompan filter (= working height / z) |
| `zoom` | Current zoom level (`z` evaluated for the current frame) |
| `t` | Current time in seconds |

`still-motion` normalises time as `clip(N / (total_frames - 1), 0, 1)` and
stores it as a sub-expression string before applying the easing function.  All
expressions are pure strings — no floats are computed in Python at eval time.

---

## Easing function mapping

Each easing function in `filter_graph.py` takes a normalised time expression
string `t_var` (already in the range [0, 1]) and returns a new ffmpeg
expression string.  The four built-in curves:

### linear

```
t_var
```

Identity.  Used as-is.

### ease-in (quadratic)

```
(t_var)*(t_var)
```

Starts slow, accelerates.  Maps to `t²`.

### ease-out (quadratic)

```
1-(1-(t_var))*(1-(t_var))
```

Starts fast, decelerates.  Maps to `1 - (1-t)²`.

### ease-in-out (quadratic, C1 continuous)

```
if(lt((t_var),0.5),2*(t_var)*(t_var),1-2*(1-(t_var))*(1-(t_var)))
```

Slow start, fast middle, slow end.  Implemented with ffmpeg's `if(lt(...))`
conditional.  The two branches are `2t²` (t < 0.5) and `1 - 2(1-t)²` (t ≥ 0.5).
Both branches equal 0.5 at `t = 0.5`, so the curve is continuous.

---

## zoom expression

The `z=` parameter controls the zoom level at each frame.  It must always be
`>= 1.0`; values below 1.0 cause ffmpeg to error.

`zoom_expr()` in `filter_graph.py` builds:

```
zoom_start + (zoom_end - zoom_start) * eased_t
```

Where `eased_t` is the easing function applied to the normalised frame time.
When `zoom_start == zoom_end`, a bare float string is returned — ffmpeg
evaluates it as a constant, which is slightly faster than evaluating the full
expression on every frame.

---

## x and y expressions

The `x=` and `y=` parameters set the top-left corner of the zoom window in the
working canvas.  The window is `ow` pixels wide and `oh` pixels tall.

To centre the zoom anchor at fractional position `(focus_x, focus_y)`:

```
x = max(0, iw * focus_x - ow/2)
y = max(0, ih * focus_y - oh/2)
```

`max(0, ...)` prevents negative coordinates (the window going outside the left
or top edge).  There is no right/bottom guard because zoompan clips internally.

When a pan is requested (`focus != focus_end`), the anchor is linearly
interpolated using the eased time:

```
x = max(0, iw * (focus_x + (focus_end_x - focus_x) * eased_t) - ow/2)
```

---

## Adding a new easing function

1. Write a function in `filter_graph.py` with the signature
   `(t_var: str) -> str`.
2. Add it to `EASING_MAP` with a lowercase key.
3. Update the `Literal` type on `Motion.easing` in `models.py`.
4. Add a test in `tests/test_filter_graph.py` that verifies the expression
   evaluates to the correct float at `t=0`, `t=0.5`, and `t=1` (use
   ffmpeg's `-f lavfi -i nullsrc -vf "geq=..."` if needed, or a Python
   eval of the simplified expression).
5. Update this document.

---

## Known limitations (v0.1)

- The `zoompan` filter is single-threaded in ffmpeg.  Parallel workers in
  `Slideshow` work around this by rendering clips concurrently in separate
  subprocesses.
- `zoompan` requires the input to be a video stream.  Still images are looped
  with `-loop 1`.  The input `d` parameter must equal `fps * duration` exactly;
  off-by-one errors cause ffmpeg to terminate the zoompan filter early, leaving
  a black tail.  `filter_graph.build_zoompan_filter` uses `round()` to match
  the frame count that ffmpeg derives from `-t`.
- Hardware-accelerated codecs (NVENC, VideoToolbox) are not tested.  Pass
  `RenderConfig(video_codec="h264_nvenc", preset="p4")` at your own risk.
