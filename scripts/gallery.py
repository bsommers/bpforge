"""Build a local review page from a split manifest, with no network dependencies."""

from html import escape
from urllib.parse import quote


def gallery(split, records, styles):
    header = f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Blueprint Forge · {split}</title>
    <style>
    body{{font:16px system-ui;background:#111d28;color:#eef3f7;margin:0 auto;max-width:1300px;padding:3vw}}
    h1{{font:clamp(32px,5vw,60px) Georgia;margin:.4em 0}}small{{letter-spacing:.12em;color:#8fd2cc}}
    section{{border-top:1px solid #45515d;padding:1.2em 0;margin-top:2em}}
    div{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:16px}}
    figure{{margin:0}}img{{width:100%;display:block;aspect-ratio:1;object-fit:contain;background:#182b3d}}
    figcaption,p{{color:#c2cfd8;line-height:1.5}}a{{color:#8fd2cc}}summary{{cursor:pointer;padding:1em 0}}
    </style><body><small>BLUEPRINT FORGE &nbsp; / &nbsp; {split.upper()}</small>
    <h1>Illustration studies</h1>
    <p>{len(records)} subjects · Synthetic photos and independent style references.
    The other plates come from bpforge. Select an image for its full size.</p>"""
    blocks = [header]
    for row in records:
        base = quote(row["id"], safe="/")

        def tile(name, label, base=base):
            url = f"{base}/{name}.png"
            return f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{label}"></a><figcaption>{label}</figcaption></figure>'

        blocks.append(
            f"<section><small>{escape(row['id'])}</small><h2>{escape(row['subject'])}</h2><div>"
        )
        blocks.extend(
            [
                tile("source", "Source"),
                tile("reference", "Independent reference"),
                tile("blue", "Blue"),
                tile("vellum", "Vellum"),
            ]
        )
        blocks.append(
            "</div><details><summary>More paper styles and transparent ink</summary><div>"
        )
        blocks.extend(
            tile(s, s.title()) for s in [*styles, "ink"] if s not in ("blue", "vellum")
        )
        blocks.append(
            f'</div></details><a href="{base}/prompt.md">Prompt</a></section>'
        )
    return "".join(blocks) + "</body></html>"
