"""UI components package (lazy exports so PySide6 desktop skips Streamlit imports)."""

__all__ = ["render_autonomy_dial", "render_explanation_deck"]


def __getattr__(name: str):
    if name == "render_autonomy_dial":
        from ui.components.autonomy_dial import render_autonomy_dial
        return render_autonomy_dial
    if name == "render_explanation_deck":
        from ui.components.explanation_deck import render_explanation_deck
        return render_explanation_deck
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
