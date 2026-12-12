<p align="center">
  <img src="assets/images/logo.webp" alt="Thumbnail Swap logo" width="84" />
</p>

<h1 align="center">Thumbnail Swap — Video Cover Changer for Windows</h1>

<p align="center">
  Change video thumbnails in Windows 10/11 File Explorer in one click — 100% local, offline, and with zero re-encoding.
</p>

<p align="center">
  <a href="https://besttoolsforever.github.io/thumbnailswap/"><strong>Official Website &amp; Interactive Demo</strong></a>
  &nbsp;·&nbsp;
  <a href="https://apps.microsoft.com/detail/9PM8VL47SD2D?cid=github_readme"><strong>Download on Microsoft Store (5 Free Swaps + Lifetime PRO)</strong></a>
  &nbsp;·&nbsp;
  <a href="https://besttoolsforever.github.io/thumbnailswap/support.html"><strong>Support</strong></a>
  &nbsp;·&nbsp;
  <a href="https://besttoolsforever.github.io/thumbnailswap/legal.html"><strong>Legal</strong></a>
</p>

---

## About Thumbnail Swap

**Thumbnail Swap** is a fast, 100% local and offline utility for **Windows 10 and Windows 11** that lets you organize and customize video covers directly from the Windows File Explorer right-click menu.

- **One-Click Explorer Integration:** Right-click any supported video (`.mp4`, `.m4v`, `.mkv`, and most `.mov` files) and select **Change Thumbnail**.
- **Smart Frame Suggestions (*van der Corput*):** Browse evenly distributed frames across the video timeline without repeats.
- **Fine Timeline Scrubbing:** Jump to any exact moment down to centiseconds and individual frames.
- **Native-Resolution Frame Export:** Save any frame in lossless PNG or high-quality JPG at the video's original resolution.
- **Hide Preview & Reset:** Apply a clean neutral color or preset cover image to keep folders tidy, or reset custom covers back to original.
- **Zero Re-Encoding:** Updates only the embedded cover stream without degrading video or audio quality.

---

## Open-Source Transparency

This public repository serves two purposes:

1. **Official Website & Interactive Simulator:** Hosts `index.html`, `support.html`, and `legal.html`, including the live browser simulator so anyone can test the workflow before installing.
2. **Public Security & Privacy Audit:** Publishes the core Python processing engine (`src/thumbnail_swap/`) so anyone can inspect how videos and thumbnails are handled locally—verifying that Thumbnail Swap operates **100% offline**, with **zero telemetry** and **zero data collection**.

The **Microsoft Store** edition packages this verified engine into a ready-to-use Windows installer complete with the desktop GUI, native File Explorer context-menu integration, and automatic updates.

---

## Repository Structure

```text
.
├── index.html                 # Official landing page and interactive browser simulator
├── support.html               # Help center and frequently asked questions (FAQ)
├── legal.html                 # EULA, Privacy Policy, and third-party license notices
├── assets/                    # Logos, previews, seasonal decorator, and optimized demo frames
├── src/
│   └── thumbnail_swap/        # Open-source FFmpeg cover-processing core
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── core.py
│       └── cover.py
├── LICENSE                    # MIT License
└── README.md
```

---

## Licensing & Third-Party Notices

The open-source code in this repository is licensed under the **MIT License** ([LICENSE](LICENSE)).

Thumbnail Swap bundles **FFmpeg** and **FFprobe** (LGPL) for local media processing. Complete third-party license notices and attribution details are available on the [Legal &amp; Open-Source Notices](https://besttoolsforever.github.io/thumbnailswap/legal.html#notices) page.

## Disclaimer

This software and source code are provided **"AS IS"**, without warranty of any kind, express or implied, including but not limited to the warranties of merchantability, fitness for a particular purpose, and noninfringement. In no event shall the authors or copyright holders be liable for any claim, damages, or data loss arising from the use of this software. Keep backups of important media files before modifying them.

<p align="center">
  <br />
  <a href="https://besttoolsforever.github.io/thumbnailswap/">
    <img src="assets/images/logo_BestToolsForever_Name.svg" alt="BestToolsForever" width="180" />
  </a>
</p>
