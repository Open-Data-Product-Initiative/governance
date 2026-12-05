"""Reusable action box for content-specific page heroes."""
from html import escape


def hero_action(url, eyebrow, title, description):
    return (f'<a class="hero-action" href="{escape(url, quote=True)}">'
            f'<span>{escape(eyebrow)}</span><strong>{escape(title)}</strong>'
            f'<span>{escape(description)} →</span></a>')
