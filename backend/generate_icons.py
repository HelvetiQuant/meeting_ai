"""Generate frontend app icons using OpenAI gpt-image-1 API.

Produces:
  - App icon (1024x1024) for Electron window + installer
  - Sidebar logo mark (512x512) for the app UI
  - Login screen hero icon (1024x1024)
  - Confidential shield badge (512x512)
  - Avatar states: idle, thinking, speaking, listening (512x512 each)
  - Feature icons: tasks, insights, knowledge-graph, onboarding, live-meeting

Usage:
  cd backend
  python generate_icons.py

Requires OPENAI_API_KEY in .env or environment.
"""
import base64
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# Load .env from backend directory
load_dotenv(Path(__file__).parent / ".env")

API_KEY = os.getenv("OPENAI_API_KEY", "")
if not API_KEY:
    print("ERROR: OPENAI_API_KEY not found in .env")
    sys.exit(1)

client = OpenAI(api_key=API_KEY)

OUTPUT_DIR = Path(__file__).parent.parent / "frontend" / "public" / "icons"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ICONS = [
    {
        "name": "app-icon",
        "prompt": (
            "A modern, minimalist app icon for 'Meeting Intelligence Platform' (MIP). "
            "A stylized letter 'M' formed by soundwave/audio bars merging into a brain/neural network pattern. "
            "Gradient from indigo (#6366f1) to purple (#a855f7) on a dark navy (#0a0a0f) background. "
            "Flat design, clean, professional, suitable as a Windows desktop application icon. "
            "No text, no letters besides the abstract M shape. Rounded corners feel."
        ),
    },
    {
        "name": "logo-mark",
        "prompt": (
            "A minimalist logo mark: a circular badge with a stylized soundwave transforming into "
            "a spark/star at the center. Gradient indigo to purple. Dark background. "
            "Clean, geometric, modern. No text. Suitable as a sidebar avatar."
        ),
    },
    {
        "name": "login-hero",
        "prompt": (
            "An abstract, futuristic illustration representing AI meeting intelligence: "
            "floating speech bubbles with neural network connections, audio waveforms, "
            "and subtle lock/shield icon for security. Indigo-purple gradient on dark background. "
            "Elegant, professional, minimal. No text."
        ),
    },
    {
        "name": "confidential-shield",
        "prompt": (
            "A minimalist shield icon with a lock symbol inside, surrounded by subtle encryption/key patterns. "
            "Indigo to purple gradient. Dark navy background. Clean, flat, modern. No text. "
            "Suitable as a UI badge icon for confidential/encrypted meetings."
        ),
    },
    {
        "name": "avatar-idle",
        "prompt": (
            "A friendly, minimalist AI assistant avatar in idle state: a glowing orb with subtle "
            "pulse rings, indigo-purple gradient, on dark background. Smooth, modern, approachable. "
            "No text. Suitable as a digital assistant avatar."
        ),
    },
    {
        "name": "avatar-thinking",
        "prompt": (
            "A friendly, minimalist AI assistant avatar in thinking state: a glowing orb with "
            "rotating thought particles and gears, indigo-purple gradient, on dark background. "
            "Smooth, modern, approachable. No text."
        ),
    },
    {
        "name": "avatar-speaking",
        "prompt": (
            "A friendly, minimalist AI assistant avatar in speaking state: a glowing orb with "
            "outward soundwave rings, indigo-purple gradient, on dark background. "
            "Smooth, modern, approachable. No text."
        ),
    },
    {
        "name": "avatar-listening",
        "prompt": (
            "A friendly, minimalist AI assistant avatar in listening state: a glowing orb with "
            "inward concentric rings, indigo-purple gradient, on dark background. "
            "Smooth, modern, approachable. No text."
        ),
    },
    {
        "name": "icon-tasks",
        "prompt": (
            "A minimalist icon representing tasks/checklist: a clean clipboard with checkmarks, "
            "indigo-purple gradient strokes on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-insights",
        "prompt": (
            "A minimalist icon representing AI insights: a lightbulb with neural network connections "
            "inside, indigo-purple gradient on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-knowledge",
        "prompt": (
            "A minimalist icon representing a knowledge graph: interconnected nodes with edges, "
            "forming a network shape, indigo-purple gradient on dark navy background. Flat, modern, geometric. "
            "No text. Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-onboarding",
        "prompt": (
            "A minimalist icon representing onboarding/wizard: a rocket launching with a subtle "
            "spark trail, indigo-purple gradient on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-live",
        "prompt": (
            "A minimalist icon representing live recording: a microphone with a pulsing red dot "
            "and soundwave arcs, indigo-purple gradient with red accent on dark navy background. "
            "Flat, modern, geometric. No text. Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-dashboard",
        "prompt": (
            "A minimalist icon representing a dashboard: four quadrants with different chart shapes "
            "(bar, line, pie, metric), indigo-purple gradient on dark navy background. "
            "Flat, modern, geometric. No text. Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-meetings",
        "prompt": (
            "A minimalist icon representing meetings: two stylized people figures with a speech bubble, "
            "indigo-purple gradient on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-settings",
        "prompt": (
            "A minimalist icon representing settings: a gear/cog with a smaller gear, "
            "indigo-purple gradient on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "icon-privacy",
        "prompt": (
            "A minimalist icon representing privacy: a shield with a keyhole, "
            "indigo-purple gradient on dark navy background. Flat, modern, geometric. No text. "
            "Suitable as a navigation icon in a professional desktop app."
        ),
    },
    {
        "name": "login-bg",
        "prompt": (
            "A wide abstract background for a login screen: dark navy (#0a0a14) with subtle "
            "indigo-purple gradient mesh, floating geometric shapes, soundwave patterns, "
            "and neural network nodes. Elegant, professional, minimal. No text, no people. "
            "Suitable as a desktop app login background."
        ),
    },
]


def generate_icon(spec: dict) -> None:
    name = spec["name"]
    prompt = spec["prompt"]
    out_path = OUTPUT_DIR / f"{name}.png"

    if out_path.exists():
        print(f"  [skip] {name}.png already exists")
        return

    print(f"  [gen]  {name}...")
    try:
        response = client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            size="1024x1024",
            n=1,
        )
        b64 = response.data[0].b64_json
        if b64:
            img_data = base64.b64decode(b64)
            out_path.write_bytes(img_data)
            print(f"  [ok]   saved {out_path.name} ({len(img_data) // 1024}KB)")
        else:
            print(f"  [err]  {name}: no image data returned")
    except Exception as exc:
        print(f"  [err]  {name}: {exc}")


def main():
    print(f"Generating {len(ICONS)} icons to {OUTPUT_DIR}")
    print()
    for spec in ICONS:
        generate_icon(spec)
    print(f"\nDone! {len(ICONS)} icons saved in frontend/public/icons/")


if __name__ == "__main__":
    main()
