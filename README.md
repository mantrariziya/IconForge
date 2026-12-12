# MantOS IconForge

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-Fluent_UI-2563EB?style=for-the-badge&logo=python&logoColor=white)](https://github.com/TomSchimansky/CustomTkinter)
[![Pillow](https://img.shields.io/badge/Pillow-RGBA_ICO-059669?style=for-the-badge&logo=python&logoColor=white)](https://python-pillow.org/)

A responsive Fluent Dark Studio utility built with Python, CustomTkinter, and Pillow to convert single or batch images (PNG, JPG, WebP, BMP, TIFF) into crisp multi-resolution 32-bit RGBA PNG-compressed Windows `.ico` files (`16x16` through `256x256`) and complete website favicon packs (`favicon.ico`, Apple Touch, Android Chrome PWA PNGs, `site.webmanifest`, and HTML tags).

![MantOS IconForge Preview](screenshots/preview.png)

---

## Why This Project?

Standard Pillow `.save(..., format="ICO")` pipelines often lose crispness or struggle with flexible per-layer selection and aspect-ratio preservation across non-square artwork, while web projects need a matching set of browser, iOS, Android, and Windows favicon files.

* Encodes each selected layer (`16`, `24`, `32`, `48`, `64`, `128`, `256` px) directly as 32-bit RGBA PNG payloads using standard Windows ICO binary directory headers.
* Exports complete Web Favicon Packs (`favicon.ico`, `16x16`, `32x32`, `48x48`, `150x150` MS tile, `180x180` Apple Touch, `192x192` & `512x512` Android Chrome PNGs, `site.webmanifest`, and `favicon-tags.txt`).
* Handles non-square images cleanly with **Fit & Pad (Transparent)**, **Center Square Crop**, or **Stretch Square** modes, plus EXIF auto-orientation and live preview.

---

## Features

| Feature | Description | Status |
|---|---|---|
| Multi-Resolution ICO Encoder | Packs any selected combination of `16`–`256` px PNG layers into standard `.ico` headers. | Complete |
| Aspect-Safe Preprocessing | Fit & Pad transparent canvas, center square crop, or stretch with EXIF transpose support. | Complete |
| Batch & Live Preview | Preview selected image metadata and convert multiple files into `~/Pictures/MantOS IconForge`. | Complete |
| Fluent Dark Studio UI & CLI | High-DPI CustomTkinter UI with Windows 11 dark titlebar, Help dialog, and `--cli` mode. | Complete |

---

## Tech Stack & Dependencies

| Layer | Technology | Purpose |
|---|---|---|
| Desktop UI | `customtkinter` & `tkinter` | Dark Fluent 2-column layout, live thumbnail preview, and Help window |
| Image & ICO Engine | `Pillow` & `struct` | High-quality LANCZOS resizing and 32-bit PNG-in-ICO binary serialization |
| Concurrency | `threading` & `queue.Queue` | Background batch icon building with live progress bar updates |

---

## Project Structure

```text
MantOS IconForge/
├── MantOS_IconForge.py                    # Application source & entry point
├── LICENSE                                # MIT License
├── README.md
├── requirements.txt
├── MantOS - IconForge Setup.exe           # Signed Windows installer
├── assets/
│   └── icons/
│       └── my_icon.ico
└── docs/
    ├── HOW_TO_USE.txt
    └── LICENSE.txt
└── screenshots/
    └── preview.png
```

---

## Getting Started

1. Clone the repository:
   ```bash
   git clone https://github.com/mantrariziya/IconForge.git
   cd IconForge
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python MantOS_IconForge.py
   ```
4. Optional CLI mode:
   ```bash
   python MantOS_IconForge.py --cli input.png output.ico
   python MantOS_IconForge.py --cli input.png ./favicons --favicon --name "My Site"
   ```
5. Optional (Windows): Install directly via `MantOS - IconForge Setup.exe`.

---

## Author

Mantra Riziya

[![Portfolio](https://img.shields.io/badge/Portfolio-mantos.in-22D3EE?style=flat&logo=googlechrome&logoColor=white)](https://mantos.in)
[![GitHub](https://img.shields.io/badge/GitHub-mantrariziya-181717?style=flat&logo=github)](https://github.com/mantrariziya)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-mantra--riziya-0A66C2?style=flat&logo=linkedin)](https://linkedin.com/in/mantra-riziya-7aa1752b6)
[![Email](https://img.shields.io/badge/Email-riziyamantra@gmail.com-D14836?style=flat&logo=gmail)](mailto:riziyamantra@gmail.com)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

