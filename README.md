# Home Security Alarm

A self-contained HTML product page for an AI-designed **Home Security Alarm** hardware project — a door-contact alarm built around an ESP32-C3 that triggers an audible buzzer and status LED on unauthorized entry.

## Contents

| File | Description |
| --- | --- |
| `home_security_alarm.html` | The complete, self-contained product page. Open in any browser. |
| `colors_and_type.css` | The DKube design-system theme (colors & type tokens) used by the page. |
| `create_a_ad_video_for_home_sec.mp4` | Product ad video (also embedded in the HTML). |
| `hero.png` | Hero product render (also embedded in the HTML). |
| `product.json` | Source project data the page is generated from. |
| `build_html.py` | Generator script that assembles the HTML from the data and assets. |

## The page

`home_security_alarm.html` is fully self-contained — the theme CSS, the ad video, and the hero image are all embedded inline (the video and hero as base64 data URIs), so the single file renders without any local assets. It includes:

- Hero with project render and key stats
- The embedded product ad video
- The original prompt and AI-generated design plan
- Component cards with images, prices, and buy links
- A complete bill of materials (~$21 total, 20 components)
- Electrical wiring connections
- A four-phase build guide (fabricate → wire → bring-up → assemble)
- Required tools and assumptions

## Rebuilding

```bash
python3 build_html.py
```

This regenerates `home_security_alarm.html` from `product.json`, `colors_and_type.css`, `create_a_ad_video_for_home_sec.mp4`, and `hero.png`.
