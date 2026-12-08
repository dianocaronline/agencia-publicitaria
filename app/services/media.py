from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError

SLOTS = ('hero','media','tech','connect','ai','cloud')

def prepare_image(upload):
    raw=upload.stream.read(900001)
    if len(raw)>900000:
        raise ValueError('Imagen superior a 900 KB.')
    try:
        with Image.open(BytesIO(raw)) as im:
            if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>16000000:
                raise ValueError('Usa JPG, PNG o WebP de hasta 16 megapíxeles.')
            im=ImageOps.exif_transpose(im).convert('RGB')
            im.thumbnail((1600,1200))
            out=BytesIO()
            im.save(out,format='WEBP',quality=82)
            return out.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError('Imagen inválida.') from exc
