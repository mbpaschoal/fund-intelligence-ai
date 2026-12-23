"""Local Streamlit entry point. The local workbench is opt-in."""
import base64
import json
from pathlib import Path
import re

import streamlit as st

from engine import build

WEB = Path(__file__).resolve().parent / "web"


def render(report):
    """Embed only repository assets. Keep evidence out of executable markup."""
    page = (WEB / "index.html").read_text(encoding="utf-8")
    # The static site's self-only policy would reject inline, local resources.
    page = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', page)
    css = (WEB / "style.css").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="./style.css">', f"<style>{css}</style>")
    page = page.replace('<script src="./app.js" defer></script>', '')
    lab = (WEB / "lab.js").read_text(encoding="utf-8")
    styles = (WEB / "lab.css").read_text(encoding="utf-8")
    page = page.replace('<link rel="stylesheet" href="./lab.css">', f"<style>{styles}</style>")
    page = page.replace('<script src="./lab.js" defer></script>', '')
    js += f"</script><script>{lab}"
    data = json.dumps(report, allow_nan=False).replace("<", r"\u003c")
    script = f"<script>window.localReport={data};\n{js}</script>"
    page = page.replace("</body>", script + "</body>")
    for name in ("mark", "fund-wave", "fund-ribbon"):
        path = f"./assets/{name}.svg"
        if path in page:
            encoded = base64.b64encode((WEB / path).read_bytes()).decode("ascii")
            page = page.replace(path, "data:image/svg+xml;base64," + encoded)
    return page


def main():
    st.set_page_config(page_title="Fund Intelligence AI", layout="wide")
    st.html("""<style>
    .stMainBlockContainer {padding: 1rem 0 0; max-width: none}
    header[data-testid="stHeader"] {display:none}
    </style>""")
    if st.toggle("Laboratório local / Local workbench", key="workbench"):
        from workspace import show
        show()
        return
    try:
        page = render(build())
    except (ValueError, OSError):
        st.error("Amostras indisponíveis ou inválidas. Restaure os originais. / "
                 "Invalid or missing samples. Restore the originals.")
        if st.button("Tentar novamente / Retry"):
            st.rerun()
        return
    st.iframe(page, height="content", tab_index=0)


if __name__ == "__main__":
    main()
