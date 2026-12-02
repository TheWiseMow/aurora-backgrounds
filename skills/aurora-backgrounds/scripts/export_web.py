"""Export responsive WebP delivery assets from a PNG master, with measured sizes."""
import argparse
import json
from pathlib import Path
from PIL import Image


def export(master, out, widths=(480,960,1440), quality=88):
    master, out = Path(master), Path(out)
    if not 1 <= quality <= 100 or not widths or any(type(w) is not int or w < 64 or w > 4096 for w in widths):
        raise ValueError("Use quality 1..100 and widths 64..4096")
    with Image.open(master) as source:
        source.load()
        if source.width*source.height > 10_000_000:
            raise ValueError("Master exceeds 10 million pixels")
        source=source.convert('RGB')
        sizes=sorted(set(min(w,source.width) for w in widths))
        names=[f'aurora-{w}.webp' for w in sizes]
        if any((out/name).exists() for name in names+['delivery.json','picture.html']):
            raise ValueError("Delivery output exists; use a fresh directory")
        out.mkdir(parents=True,exist_ok=True)
        records=[]
        for w,name in zip(sizes,names):
            h=round(source.height*w/source.width)
            resized=source.resize((w,h),Image.Resampling.LANCZOS)
            resized.save(out/name,'WEBP',quality=quality,method=6)
            records.append(dict(file=name,width=w,height=h,bytes=(out/name).stat().st_size))
        report=dict(master=master.name,master_bytes=master.stat().st_size,quality=quality,
                    note='Lossy delivery exports. Inspect texture and banding at intended display size. No upscaling.',variants=records)
        (out/'delivery.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        srcset=', '.join(f'{r["file"]} {r["width"]}w' for r in records)
        snippet=f'''<!-- Decorative image: adapt sizes to the actual container. Use separate art direction for portrait vs landscape. -->
<img src="{records[-1]['file']}" srcset="{srcset}"
     sizes="100vw" width="{source.width}" height="{source.height}" alt=""
     style="display:block;width:100%;height:auto" />
<!-- Do not lazy-load an above-the-fold hero. Use loading="lazy" for offscreen instances.
     Put these assets through the host framework image pipeline where available.
     This example uses modern WebP; add a fallback if the project's browser targets require it. -->
'''
        (out/'picture.html').write_text(snippet,encoding='utf-8')
        return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--master',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--widths',type=int,nargs='+',default=[480,960,1440])
    p.add_argument('--quality',type=int,default=88)
    a=p.parse_args()
    try:
        print(json.dumps(export(a.master,a.out,a.widths,a.quality),indent=2))
    except (ValueError,OSError) as exc:
        p.error(str(exc))
