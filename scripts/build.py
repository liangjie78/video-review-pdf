"""Build a lossless image-only lecture PDF and compare protected pixels."""
import argparse
import hashlib
import json
from pathlib import Path
import pymupdf as pdf


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def rect(coords, bounds):
    require(isinstance(coords, list) and len(coords)==4 and
            all(type(n) is int for n in coords), f"Expected four integer pixel edges: {coords}")
    box = pdf.Rect(coords)
    require(not box.is_empty and bounds.contains(box), f"Invalid box {coords} in {bounds}")
    return box


def bitmap(path):
    require(path.suffix.lower()==".png", f"Expected PNG: {path}")
    pix = pdf.Pixmap(str(path))
    if pix.n == 4 and pix.alpha and pix.samples[3::4].count(255) == pix.width * pix.height:
        pix = pdf.Pixmap(pix,0)
    require(pix.n == 3 and not pix.alpha, f"Expected opaque RGB PNG: {path}")
    return pix


def check_same(source, result, box, label):
    require(source.width == result.width and result.height >= source.height and
            result.n == 3, f"Resolution changed: {label}")
    x,y,r,b = map(int,box)
    a,c = source.samples_mv, result.samples_mv
    for k in range(y,b):
        start = k*source.stride+3*x
        end = k*source.stride+3*r
        require(a[start:end] == c[start:end], f"{label}: protected pixels changed on row {k}")


def compose(base, spec):
    src = bitmap(base / spec["frame"])
    w,h = src.width,src.height
    extra = spec.get("extend",0)
    require(type(extra) is int and extra >= 0 and w>h+extra, "Expected a landscape page")
    original = pdf.Rect(0,0,w,h)
    edits = spec.get("edits",[])
    require(isinstance(edits,list), "edits must be an array")
    require(edits or "keep" not in spec, "Use keep only with edits")
    require(not edits or "keep" in spec, "Specify keep rectangles for edits")
    keep = ([rect(b, original) for b in spec["keep"]] if edits else [original])
    require(keep, "Protect the question and the knowledge region")
    require(extra==0 or edits, "Unused extension")
    boxes = []
    with pdf.open() as layout:
        page = layout.new_page(width=w,height=h+extra)
        page.insert_image(original, pixmap=src)
        for e in edits:
            target = rect(e["to"],page.rect)
            require(not any(target.intersects(z) for z in keep+boxes),
                    f"Edit overlaps a protected or edited area: {target}")
            boxes.append(target)
            patch = bitmap(base / e["image"])
            with pdf.open() as temp:
                layer = temp.new_page(width=patch.width,height=patch.height)
                layer.insert_image(layer.rect,pixmap=patch)
                crop = rect(e["crop"],layer.rect) if "crop" in e else layer.rect
                # Isolate fractional clip rounding inside a separate PDF canvas.
                with pdf.open() as slot:
                    panel = slot.new_page(width=target.width,height=target.height)
                    panel.show_pdf_page(panel.rect,temp,0,clip=crop,keep_proportion=True)
                    page.insert_image(target,pixmap=panel.get_pixmap(alpha=False))
        image = page.get_pixmap(alpha=False)
    if extra:
        require(any(z.y1>h for z in boxes), "No content in the extension")
    for region in keep:
        check_same(src,image,region,spec["title"])
    return image,keep


def digest(pm):
    return hashlib.sha256(pm.samples_mv).hexdigest()


def export(path, rows):
    with pdf.open() as d:
        for row in rows:
            img = pdf.Pixmap(str(row["png"]))
            p = d.new_page(width=img.width/2,height=img.height/2)
            p.insert_image(p.rect,pixmap=img)
        toc = [[1,row["title"],i] for i,row in enumerate(rows,1)]
        d.set_toc(toc)
        d.save(path,deflate=True,garbage=4)
    with pdf.open(path) as book:
        require(not book.is_repaired and len(book)==len(rows) and book.get_toc()==toc,
                f"Page count / bookmarks: {path}")
        for p,row in zip(book,rows):
            label = f"{path.name} page {p.number+1}"
            require(len(p.get_image_info())==1 and len(p.get_images())==1 and
                    p.rect.width>p.rect.height and not p.get_text() and not p.get_fonts()
                    and not p.get_drawings() and not list(p.annots()),label)
            pm = pdf.Pixmap(book,p.get_images()[0][0])
            require(digest(pm)==row["sha256"], f"Embedded image mismatch: {label}")
            rendered = p.get_pixmap(matrix=pdf.Matrix(2,2))
            require(digest(rendered)==row["sha256"], f"Render mismatch: {label}")
    print(f"{path.name}: {len(rows)} pages verified")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("out",type=Path,help="New output folder")
    ap.add_argument("--parts",action="store_true",help="Export each contiguous part")
    opt = ap.parse_args()
    pages = json.loads(opt.manifest.read_text(encoding="utf-8-sig"))["pages"]
    require(isinstance(pages,list) and pages,"Empty manifest")
    opt.out.mkdir(parents=True,exist_ok=False)
    proofs = opt.out/"proofs"
    proofs.mkdir()
    seen,rows,parts = {},[],{}
    for n,spec in enumerate(pages,1):
        title = spec["title"].strip()
        require(title and "\n" not in title,"Use a one-line bookmark")
        part = str(spec["part"]).strip() if opt.parts else "all"
        require(part and (part not in parts or part==rows[-1]["part"]),f"Noncontiguous part: {part}")
        image,keep = compose(opt.manifest.parent,spec)
        sha = digest(image)
        require(sha not in seen,f"Duplicate pages {seen.get(sha)}, {n}")
        seen[sha]=n
        png = proofs/f"{n:04}.png"
        image.save(str(png))
        row = dict(title=title,part=part,frame=spec["frame"],sha256=sha,
                   keep=[list(r) for r in keep],png=png)
        rows.append(row)
        parts.setdefault(part,[]).append(row)
    export(opt.out/"review.pdf",rows)
    if opt.parts:
        for i,group in enumerate(parts.values(),1):
            export(opt.out/f"part-{i:02}.pdf",group)
    for row in rows:
        row["png"]=row["png"].relative_to(opt.out).as_posix()
    (opt.out/"verified.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
