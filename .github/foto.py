"""Prepara le foto del sito: le raddrizza, le rimpicciolisce, toglie i dati nascosti (posizione GPS compresa)
e scrive foto/elenco.json, che il sito legge per sapere che cosa mostrare."""
import json, re, sys
from pathlib import Path
from PIL import Image, ImageOps
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

RADICE = Path(sys.argv[1] if len(sys.argv) > 1 else 'foto')
TIPI = {'.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif'}
LATO = 1600

def ordine(p):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', p.name.lower())]

def prepara(p):
    with Image.open(p) as im:
        orientata = im.getexif().get(0x0112, 1) != 1
        nascosti = len(im.getexif()) > 0 or 'xmp' in im.info
        if p.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'} and max(im.size) <= LATO and not orientata and not nascosti:
            return p, im.size
        icc = im.info.get('icc_profile')
        nuova = ImageOps.exif_transpose(im)
        trasparente = nuova.mode in ('RGBA', 'LA', 'P') and p.suffix.lower() in {'.png', '.webp'}
        nuova = nuova.convert('RGBA' if trasparente else 'RGB')
    nuova.thumbnail((LATO, LATO))
    for k in ('exif', 'xmp', 'XML:com.adobe.xmp'):
        nuova.info.pop(k, None)
    arrivo = p if p.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'} else p.with_suffix('.jpg')
    if arrivo != p and arrivo.exists():
        arrivo = p.with_name(p.stem + ' (2).jpg')
    opzioni = {'icc_profile': icc} if icc else {}
    if arrivo.suffix.lower() != '.png':
        opzioni['quality'] = 82
    nuova.save(arrivo, **opzioni)
    if arrivo != p:
        p.unlink()
    return arrivo, nuova.size

elenco = {}
for cartella in ('home', 'chi-siamo', 'sticker'):
    voci = []
    for p in sorted((RADICE / cartella).glob('*'), key=ordine):
        if p.suffix.lower() not in TIPI:
            continue
        try:
            p, (w, h) = prepara(p)
            voci.append({'file': p.name, 'w': w, 'h': h})
        except Exception as e:  # una foto rovinata non deve bloccare le altre
            print(f'::warning::{p} saltata: {e}')
    elenco[cartella] = voci
(RADICE / 'elenco.json').write_text(json.dumps(elenco, ensure_ascii=False, indent=1) + '\n')
print({k: len(v) for k, v in elenco.items()})
