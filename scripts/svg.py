"""Shared terminal frame for the profile SVGs."""

from html import escape

MONO = "ui-monospace, SFMono-Regular, Consolas, Liberation Mono, monospace"


def header(width: int, height: int, title: str, description: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">
  <title id="title">{escape(title)}</title>
  <desc id="description">{escape(description)}</desc>"""


def frame(width: int, height: int, filename: str) -> str:
    return f"""  <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="13" fill="#10161d" stroke="#303944"/>
  <path d="M1 38.5H{width - 1}" stroke="#27323d"/>
  <circle cx="20" cy="19.5" r="3" fill="#70dda0"/>
  <text x="32" y="24" fill="#a4b3c1" font-family="{MONO}" font-size="12">{escape(filename)}</text>"""
