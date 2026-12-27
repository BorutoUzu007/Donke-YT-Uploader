# Donke Finance — Brand & Production Style Standard

## Visual Identity
- **Aspect Ratio / Resolution:** 16:9 native **`1920×1080`** (20–24 fps H.264 `yuv420p`)
- **Subtitles:** **NO burned-in subtitles** inside the video frame — always ship a separate word-synced `.srt` file uploaded directly to YouTube captions.
- **Art Style:** 2D hand-drawn flat-cartoon illustration, clean shapes, zero gradients behind story characters (solid cream canvas), bold uniform dark ink outlines (`#252418`), centered pale-gray rounded chapter cards, zero blank gaps.

## Official Color Palette
| Token | Hex | Usage |
| --- | --- | --- |
| Cream Canvas | `#F6F2CE` | Primary background across all story & explainer scenes |
| Ink Outline | `#252418` | Uniform outlines on characters, props, cards, borders |
| Donke Fur | `#727882` | Slate-gray donkey body/head/ears |
| Donke Muzzle/Belly | `#D4D8DF` | Silver-gray muzzle and belly patch |
| Finance Tie | `#2EBD59` | Donke's emerald necktie (signature detail) |
| Danger Red | `#D93829` | Crashes, losses, stamps, fee vampire bites |
| Cash Green | `#4C9A5C` | Growth bars, cash bills, positive callouts |
| Gold | `#E8C56B` | Spotlights, baskets, highlights, premium pins |
| Card Orange | `#D97A54` | Accent cards, Bucky's awning, hammock |
| UI Dark | `#181D26` | Chalkboards, banners, headers, pills |
| Chapter Card BG | `#ECEBD9` | Centered rounded chapter card fill |

## Recurring Cast
- **Donke:** Upright flat-cartoon donkey, slate-gray fur (`#727882`), silver-gray muzzle/belly (`#D4D8DF`), emerald finance tie (`#2EBD59`), **NO hardhat**, expressive ears reacting to mood, deadpan default expression, optional reading glasses or pixel sunglasses.
  - **TTS Hygiene:** Always write `Donkey` in TTS narration text so speech models pronounce it properly; display `Donke` in scripts, titles, cards, and `.srt` captions.
- **Bucky the Beaver:** Warm brown fur (`#7A4F32`), tan muzzle (`#D8BA9B`), buck teeth, flat cross-hatched tail, green apron (`BUCKY'S CARROT JUICE`).
- **Mr. Market:** Unhinged cream alpaca (`#EFE6CE`) in a crooked burgundy suit (`#7B2D3E`) — manic grin with confetti when prices soar, sobbing waterfall tears in rain during crashes.
- **Ferdinand the Fox:** Sleek orange fox (`#D4622A`) in a tailored navy pinstripe suit (`#1F2D45`), gold monocle (`#E8C56B`), gold lapel pin, leather briefcase.

## Audio Mix Standards
| Track | Content | Target Level |
| --- | --- | --- |
| `A1` | Deadpan narration (Thaddeus / `thaddeus.wav`), normalized `loudnorm=I=-16:TP=-1.5:LRA=11`, **`48 kHz` stereo AAC `192 kbps`** | Foreground (`-16 LUFS`) |
| `A2` | `sfx-kit` / NumPy SFX (pops, paper rustles, register dings, thuds, whistles, stamps, chimes) | `-14 dB` to `-18 dB` |
| `A2` | Lo-fi bass bed (`78 BPM`, `Fmaj7–Dm7–Bbmaj7–C7`), sidechain-ducked under `A1` | `~ -26 dB` |

## Pacing & Chapter Structure
- **Target runtime:** `7:30 – 8:30` (~`1,100` spoken words at ~`140 wpm`, deadpan `@monkebiznis` pacing)
- **Structure:** 6 Acts separated by 5 clean rounded chapter cards (`I` – `V`), ending on a hook for the next episode + **Unified End Card** (`NEXT EPISODE` banner, `SUBSCRIBE → SUBSCRIBED ✓`, `COMMENTS` prompt, Donke waving).
