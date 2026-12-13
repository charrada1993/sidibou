from io import BytesIO
import qrcode
from qrcode.constants import ERROR_CORRECT_H


def generate_qr_png_bytes(url: str, box_size: int = 10, border: int = 3) -> bytes:
    """Generate a high-contrast Mediterranean Navy QR code PNG in memory."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#123047", back_color="#FFFFFF")
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()
