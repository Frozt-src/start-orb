# Start Orb

Turn the Windows 11 Start button into a dark glass orb, a curl of white smoke, or one of 14 other built-in animations. Hover to play at 1.5× speed. Hold the button to run the animation backwards, then release to resume forward playback.

[![Five Start Orb presets on the Windows 11 taskbar, followed by Obsidian responding to the pointer](docs/start-orb-preview.gif)](https://raw.githubusercontent.com/Frozt-src/start-orb/main/docs/start-orb-preview.mp4)

[Watch all 16 orbs in the 1080p film (47 seconds, MP4)](https://raw.githubusercontent.com/Frozt-src/start-orb/main/docs/start-orb-preview.mp4)

## Try Start Orb

Start Orb 1.1.0 targets Windows 11 x64 and was tested on build 26300. Follow the [Windhawk catalog submission](https://github.com/ramensoftware/windhawk-mods/pull/7858) for its review status.

To try the submitted version locally, open [the raw mod source](https://raw.githubusercontent.com/Frozt-src/start-orb/main/mod/start-orb.wh.cpp). In [Windhawk](https://windhawk.net/), create a new local mod, replace the template with the full source, and compile it. Once enabled, open the mod’s **Settings**, choose an **Orb** and a **Size**, and click **Save settings**. All 16 built-in orbs work offline.

## Use your own artwork

Choose **Custom**, then enter a local path under **Customize → Picture**. A PNG or JPG works for a still image. Use an animated GIF or a horizontal PNG sprite sheet for motion. For a sheet, enter its frame count and frame time in milliseconds. You can also supply separate hover and pressed pictures.

If you enter a web address, Explorer fetches the image when the mod reloads or Explorer starts. A failed fetch is retried at most once a minute.

## Build from source

With PowerShell 7 and Windhawk installed in its default Windows location, run this command from the repository root.

```powershell
pwsh -NoProfile -File tools/build.ps1 -ModId start-orb
```

The build writes `build/start-orb.dll`. The [mod source](mod/start-orb.wh.cpp) already contains all 16 sheets, so a normal build only needs that file and Windhawk’s compiler.

To change a built-in orb, edit its PNG in [assets/orbs](assets/orbs/) and run `python tools/embed_orbs.py` before building. The [embedding script](tools/embed_orbs.py) lists each preset’s frame count and playback timing. The [Obsidian generator](tools/make_obsidian_orb.py) and [sprite-sheet converter](tools/make_transparent_orb.py) use Python, NumPy, and Pillow.
