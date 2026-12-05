"""
Solid Vector SVG Icon Registry for DataMind Desktop PySide6 UI.

Replaces inconsistent platform Unicode emojis with crisp, theme-aware solid vector icons
rendered at 2x resolution via QSvgRenderer and cached by (name, color, size).
"""

from __future__ import annotations

from pathlib import Path
from PySide6.QtCore import Qt, QByteArray, QSize
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

import config
from ui.theme import get_palette


_ICON_SVGS: dict[str, str] = {
    "dashboard": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<rect x="3" y="3" width="8" height="8" rx="2"/>'
        '<rect x="13" y="3" width="8" height="8" rx="2"/>'
        '<rect x="3" y="13" width="8" height="8" rx="2"/>'
        '<rect x="13" y="13" width="8" height="8" rx="2"/>'
        '</svg>'
    ),
    "copilot": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12 2L14.6 8.4L21 11L14.6 13.6L12 20L9.4 13.6L3 11L9.4 8.4L12 2Z"/>'
        '<circle cx="18.5" cy="5.5" r="2"/>'
        '<circle cx="5.5" cy="18.5" r="1.5"/>'
        '</svg>'
    ),
    "deck": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M9 21h6v-1.5H9V21zm3-19C8.1 2 5 5.1 5 9c0 2.4 1.2 4.5 3 5.7V17c0 .6.4 1 1 1h6c.6 0 1-.4 1-1v-2.3c1.8-1.2 3-3.3 3-5.7 0-3.9-3.1-7-7-7z"/>'
        '</svg>'
    ),
    "datasets": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M3 6c0-1.1.9-2 2-2h5l2 2h7c1.1 0 2 .9 2 2v10c0 1.1-.9 2-2 2H5c-1.1 0-2-.9-2-2V6z"/>'
        '</svg>'
    ),
    "assessments": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M9 2a2 2 0 0 0-2 2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-2a2 2 0 0 0-2-2H9zm0 2h6v2H9V4zm6.7 7.3a1 1 0 0 0-1.4-1.4L11 13.2l-1.3-1.3a1 1 0 1 0-1.4 1.4l2 2a1 1 0 0 0 1.4 0l4-4z"/>'
        '</svg>'
    ),
    "progress": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<rect x="4" y="13" width="4" height="8" rx="1.2"/>'
        '<rect x="10" y="8" width="4" height="13" rx="1.2"/>'
        '<rect x="16" y="3" width="4" height="18" rx="1.2"/>'
        '</svg>'
    ),
    "instructor": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12 3L1 9l11 6 9-4.9V17h2V9L12 3z"/>'
        '<path d="M5 13.2V17c0 2.2 3.1 4 7 4s7-1.8 7-4v-3.8l-7 3.8-7-3.8z"/>'
        '</svg>'
    ),
    "admin": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M12 2L4 5.5v6c0 5.1 3.4 9.8 8 11 4.6-1.2 8-5.9 8-11v-6L12 2zm3.7 8.3a1 1 0 0 0-1.4-1.4L11 12.2l-1.3-1.3a1 1 0 0 0-1.4 1.4l2 2a1 1 0 0 0 1.4 0l4-4z"/>'
        '</svg>'
    ),
    "settings": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M10.4 2.2a1.5 1.5 0 0 1 3.2 0l.4 1.5a7.5 7.5 0 0 1 2 .8l1.3-.8a1.5 1.5 0 0 1 2.3 2.3l-.8 1.3c.3.6.6 1.3.8 2l1.5.4a1.5 1.5 0 0 1 0 3.2l-1.5.4a7.5 7.5 0 0 1-.8 2l.8 1.3a1.5 1.5 0 0 1-2.3 2.3l-1.3-.8a7.5 7.5 0 0 1-2 .8l-.4 1.5a1.5 1.5 0 0 1-3.2 0l-.4-1.5a7.5 7.5 0 0 1-2-.8l-1.3.8a1.5 1.5 0 0 1-2.3-2.3l.8-1.3a7.5 7.5 0 0 1-.8-2l-1.5-.4a1.5 1.5 0 0 1 0-3.2l1.5-.4c.2-.7.5-1.4.8-2l-.8-1.3a1.5 1.5 0 0 1 2.3-2.3l1.3.8c.6-.3 1.3-.6 2-.8l.4-1.5zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"/>'
        '</svg>'
    ),
    "logout": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M5 3h8a2 2 0 0 1 2 2v3h-2V5H5v14h8v-3h2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/>'
        '<path d="M16.3 7.3a1 1 0 0 1 1.4 0l4 4a1 1 0 0 1 0 1.4l-4 4a1 1 0 0 1-1.4-1.4L18.6 13H10a1 1 0 1 1 0-2h8.6l-2.3-2.3a1 1 0 0 1 0-1.4z"/>'
        '</svg>'
    ),
    "flame": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12.7 2.2c.2 2.4-1 4.1-2.4 5.6-1.2 1.3-2.3 2.5-2.3 4.2 0 1 .4 2 1.1 2.7-.2-.8 0-1.8.8-2.6.8-.9 1.6-1.7 1.6-3.1 1.6 1 2.9 2.7 2.9 4.8 0 1-.3 1.9-.8 2.6 1.5-.7 2.6-2.3 2.6-4.2 0-3.3-2-6.6-3.5-10zM12 22a7 7 0 0 1-7-7c0-2.6 1.2-4.8 2.8-6.6.6-.7 1.7-.1 1.5.8-.3 1.4.4 2.5 1.1 3.1.2-1.8 1.2-3.4 2.6-4.6.6-.5 1.6-.2 1.7.6.3 1.8 2.3 3.7 2.3 6.7a7 7 0 0 1-5 7z"/>'
        '</svg>'
    ),
    "gauge": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M4 6h16v2H4V6zm0 5h16v2H4v-2zm0 5h16v2H4v-2z"/>'
        '<circle cx="9" cy="7" r="2.5"/>'
        '<circle cx="15" cy="12" r="2.5"/>'
        '<circle cx="10" cy="17" r="2.5"/>'
        '</svg>'
    ),
    "check_circle": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm4.7 8.3a1 1 0 0 0-1.4-1.4L11 13.2l-2.3-2.3a1 1 0 1 0-1.4 1.4l3 3a1 1 0 0 0 1.4 0l5-5z"/>'
        '</svg>'
    ),
    "alert": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M10.3 3.6a2 2 0 0 1 3.4 0l8 13.8A2 2 0 0 1 20 20.4H4a2 2 0 0 1-1.7-3l8-13.8zM12 8a1 1 0 0 0-1 1v4a1 1 0 1 0 2 0V9a1 1 0 0 0-1-1zm0 8.2a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z"/>'
        '</svg>'
    ),
    "play": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M6.5 4.8c0-1 1.1-1.6 1.9-1.1l11 6.7c.8.5.8 1.7 0 2.2l-11 6.7c-.8.5-1.9-.1-1.9-1.1V4.8z"/>'
        '</svg>'
    ),
    "send": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M3.2 4.3c-.5-.2-1 .3-.8.8l2.5 5.8 9.1 1.1-9.1 1.1-2.5 5.8c-.2.5.3 1 .8.8l18-7c.6-.2.6-1.1 0-1.4l-18-7z"/>'
        '</svg>'
    ),
    "refresh": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12 4a8 8 0 0 0-7.7 5.8l2 .6A6 6 0 0 1 17 7.8L14.5 10H21V3.5l-2.4 2.4A8 8 0 0 0 12 4zm5.7 9.6A6 6 0 0 1 7 16.2L9.5 14H3v6.5l2.4-2.4A8 8 0 0 0 19.7 14.2l-2-.6z"/>'
        '</svg>'
    ),
    "upload": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12 3l-5.5 5.5 1.4 1.4 3.1-3.1V16h2V6.8l3.1 3.1 1.4-1.4L12 3z"/>'
        '<path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3h-2v3H6v-3H4z"/>'
        '</svg>'
    ),
    "download": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M12 16.5l5.5-5.5-1.4-1.4-3.1 3.1V3h-2v9.7L7.9 9.6 6.5 11 12 16.5z"/>'
        '<path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3h-2v3H6v-3H4z"/>'
        '</svg>'
    ),
    "search": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M10.5 3a7.5 7.5 0 1 0 4.6 13.4l4.2 4.2a1 1 0 0 0 1.4-1.4l-4.2-4.2A7.5 7.5 0 0 0 10.5 3zm-5.5 7.5a5.5 5.5 0 1 1 11 0 5.5 5.5 0 0 1-11 0z"/>'
        '</svg>'
    ),
    "save": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M4 4a2 2 0 0 1 2-2h10.6a2 2 0 0 1 1.4.6l2.4 2.4a2 2 0 0 1 .6 1.4V20a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4zm4 0v5h8V4H8zm0 10v6h8v-6H8z"/>'
        '</svg>'
    ),
    "trash": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M9 3h6l1 2h4v2H4V5h4l1-2zm-3 6h12l-1 11a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L6 9z"/>'
        '</svg>'
    ),
    "plus": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7V4z"/>'
        '</svg>'
    ),
    "users": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<circle cx="9" cy="8" r="3.5"/>'
        '<path d="M3 19c0-3.3 2.7-5 6-5s6 1.7 6 5v1H3v-1z"/>'
        '<circle cx="16.5" cy="9" r="2.5"/>'
        '<path d="M16.5 13.5c2.6 0 4.5 1.3 4.5 4.2V20h-4.5v-1.2c0-1.6-.6-3-1.6-4 .5-.2 1-.3 1.6-.3z"/>'
        '</svg>'
    ),
    "user": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<circle cx="12" cy="8" r="4"/>'
        '<path d="M4 20c0-3.9 3.6-6 8-6s8 2.1 8 6v1H4v-1z"/>'
        '</svg>'
    ),
    "bot": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<rect x="5" y="7" width="14" height="12" rx="3"/>'
        '<rect x="11" y="2" width="2" height="4" rx="1"/>'
        '<circle cx="9.5" cy="13" r="1.5" fill="#FFFFFF"/>'
        '<circle cx="14.5" cy="13" r="1.5" fill="#FFFFFF"/>'
        '</svg>'
    ),
    "cpu": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M8 5h8a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3zm1 4v6h6V9H9z"/>'
        '<rect x="9" y="1" width="2" height="3"/><rect x="13" y="1" width="2" height="3"/>'
        '<rect x="9" y="20" width="2" height="3"/><rect x="13" y="20" width="2" height="3"/>'
        '<rect x="1" y="9" width="3" height="2"/><rect x="1" y="13" width="3" height="2"/>'
        '<rect x="20" y="9" width="3" height="2"/><rect x="20" y="13" width="3" height="2"/>'
        '</svg>'
    ),
    "book": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H11v18H6.5A2.5 2.5 0 0 0 4 22V4.5zM13 2h4.5A2.5 2.5 0 0 1 20 4.5V22a2.5 2.5 0 0 0-2.5-2H13V2z"/>'
        '</svg>'
    ),
    "file": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M6 2a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6H6zm7 1.5L18.5 9H13V3.5z"/>'
        '</svg>'
    ),
    "lock": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M7 10V7a5 5 0 0 1 10 0v3h1a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h1zm2-3a3 3 0 0 1 6 0v3H9V7z"/>'
        '</svg>'
    ),
    "eye": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M12 5C6.5 5 2.2 8.7 1 12c1.2 3.3 5.5 7 11 7s9.8-3.7 11-7c-1.2-3.3-5.5-7-11-7zm0 11a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm0-2.2a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6z"/>'
        '</svg>'
    ),
    "eye_off": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M3.3 2.3a1 1 0 0 0-1.4 1.4l2.8 2.8C2.9 7.8 1.6 9.8 1 12c1.2 3.3 5.5 7 11 7 2 0 3.9-.5 5.5-1.3l2.8 2.8a1 1 0 0 0 1.4-1.4L3.3 2.3zm8.7 13.7a4 4 0 0 1-3.9-4.9l4.8 4.8c-.3.1-.6.1-.9.1zm4.6-2.4l-5.7-5.7c.4-.1.7-.1 1.1-.1a4 4 0 0 1 4.6 5.8z"/>'
        '<path d="M12 5c-1.4 0-2.7.2-3.9.6l1.7 1.7A6 6 0 0 1 18 12c0 .6-.1 1.2-.3 1.8l2.2 2.2c1.4-1.2 2.5-2.6 3.1-4-1.2-3.3-5.5-7-11-7z"/>'
        '</svg>'
    ),
    "globe": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm5.9 6h-3a13.6 13.6 0 0 0-1.3-3.7A8 8 0 0 1 17.9 8zM12 4.1c.9 1.2 1.6 2.5 2 3.9h-4c.4-1.4 1.1-2.7 2-3.9zM4.3 14a8.1 8.1 0 0 1 0-4h3.2a16 16 0 0 0 0 4H4.3zm1.8 2h3a13.6 13.6 0 0 0 1.3 3.7A8 8 0 0 1 6.1 16zm3-8h-3a8 8 0 0 1 4.3-3.7A13.6 13.6 0 0 0 9.1 8zm2.9 11.9c-.9-1.2-1.6-2.5-2-3.9h4c-.4 1.4-1.1 2.7-2 3.9zM14.3 14H9.7a14 14 0 0 1 0-4h4.6a14 14 0 0 1 0 4zm-.7 5.7A13.6 13.6 0 0 0 14.9 16h3a8 8 0 0 1-4.3 3.7zM16.5 14a16 16 0 0 0 0-4h3.2a8.1 8.1 0 0 1 0 4h-3.2z"/>'
        '</svg>'
    ),
    "external_link": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M14 3h7v7h-2V6.4l-7.3 7.3-1.4-1.4L17.6 5H14V3z"/>'
        '<path d="M5 5h6v2H5v12h12v-6h2v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/>'
        '</svg>'
    ),
    "copy": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M8 3a2 2 0 0 0-2 2v1H5a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-1h1a2 2 0 0 0 2-2V6.4L16.6 3H8zm8 1.8L18.2 7H16V4.8zM5 8h10v11H5V8z"/>'
        '</svg>'
    ),
    "key": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M15 4a5 5 0 0 0-4.9 6L3 17.1V21h4l1.5-1.5V17H11v-2.5h1.5l1.6-1.6A5 5 0 1 0 15 4zm0 3a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/>'
        '</svg>'
    ),
    "thumb_up": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M2 10h4v11H2V10zm18.5 0H14l.9-4.3.1-.7c0-.4-.2-.8-.5-1.1L13.4 3 7.8 8.6c-.5.5-.8 1.2-.8 1.9V19c0 1.1.9 2 2 2h7.6c.8 0 1.6-.5 1.9-1.3l2.6-6.1c.1-.3.2-.6.2-.9v-1.2c0-.8-.7-1.5-1.8-1.5z"/>'
        '</svg>'
    ),
    "thumb_down": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M18 3h4v11h-4V3zM3.5 14H10l-.9 4.3-.1.7c0 .4.2.8.5 1.1L10.6 21l5.6-5.6c.5-.5.8-1.2.8-1.9V5c0-1.1-.9-2-2-2H7.4c-.8 0-1.6.5-1.9 1.3l-2.6 6.1c-.1.3-.2.6-.2.9v1.2c0 .8.7 1.5 1.8 1.5z"/>'
        '</svg>'
    ),
    "flask": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M9 3h6v2h-1v4.2l4.8 7.8c.7 1.1-.1 2.5-1.4 2.5H6.6c-1.3 0-2.1-1.4-1.4-2.5L10 9.2V5H9V3z"/>'
        '</svg>'
    ),
    "formula": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M5 4h14v3h-2V6H9.8l4.5 6-4.5 6H17v-1h2v3H5v-2l5.2-6L5 6V4z"/>'
        '</svg>'
    ),
    "target": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 4a6 6 0 1 0 0 12 6 6 0 0 0 0-12zm0 3.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"/>'
        '</svg>'
    ),
    "crown": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M3 7l4.5 4.5L12 5l4.5 6.5L21 7l-2 11H5L3 7zm2 13h14v2H5v-2z"/>'
        '</svg>'
    ),
    "arrow_right": (
        '<svg viewBox="0 0 24 24" fill="{c}">'
        '<path d="M5 11h11.2l-4.6-4.6 1.4-1.4 7 7-7 7-1.4-1.4 4.6-4.6H5v-2z"/>'
        '</svg>'
    ),
}

_PIXMAP_CACHE: dict[tuple[str, str, int], QPixmap] = {}
_ICON_CACHE: dict[tuple[str, str, int], QIcon] = {}
_APP_ICON_CACHE: QIcon | None = None


def get_pixmap(name: str, color: str | None = None, size: int = 18) -> QPixmap:
    """Render a solid SVG icon as a crisp HiDPI QPixmap."""
    resolved_color = color or get_palette()["text_secondary"]
    cache_key = (name, resolved_color, size)
    if cache_key in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[cache_key]

    template = _ICON_SVGS.get(name, _ICON_SVGS["dashboard"])
    svg_bytes = template.format(c=resolved_color).encode("utf-8")

    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg_bytes))
    if renderer.isValid():
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)
        renderer.render(painter)
        painter.end()
    pm.setDevicePixelRatio(scale)
    _PIXMAP_CACHE[cache_key] = pm
    return pm


def get_icon(name: str, color: str | None = None, size: int = 18) -> QIcon:
    """Return a cached QIcon rendered from a solid SVG glyph."""
    resolved_color = color or get_palette()["text_secondary"]
    cache_key = (name, resolved_color, size)
    if cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]

    icon = QIcon(get_pixmap(name, resolved_color, size))
    _ICON_CACHE[cache_key] = icon
    return icon


def get_nav_icon(name: str, theme_name: str | None = None, size: int = 18) -> QIcon:
    """Return a dual-state QIcon for checkable sidebar navigation buttons."""
    p = get_palette(theme_name)
    icon = QIcon()
    icon.addPixmap(get_pixmap(name, p["muted"], size), QIcon.Normal, QIcon.Off)
    icon.addPixmap(get_pixmap(name, p["primary_soft_text"], size), QIcon.Normal, QIcon.On)
    icon.addPixmap(get_pixmap(name, p["primary_soft_text"], size), QIcon.Active, QIcon.On)
    return icon


def get_app_icon() -> QIcon:
    """Load the generated DataMind application icon (.png / .ico)."""
    global _APP_ICON_CACHE
    if _APP_ICON_CACHE is not None and not _APP_ICON_CACHE.isNull():
        return _APP_ICON_CACHE

    candidates = [
        config.ASSETS_DIR / "datamind_icon.png",
        config.ASSETS_DIR / "datamind_icon.ico",
        Path("assets/datamind_icon.png"),
        Path("assets/datamind_icon.ico"),
    ]
    icon = QIcon()
    for path in candidates:
        if path.exists():
            icon = QIcon(str(path))
            if not icon.isNull():
                break
    _APP_ICON_CACHE = icon
    return icon
