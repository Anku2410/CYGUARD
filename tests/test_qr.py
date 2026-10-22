import io
import qrcode
from src.qr.qr_decoder import decode_qr_bytes
def test_qr_roundtrip():
    image=qrcode.make("https://example.com/login")
    buf=io.BytesIO(); image.save(buf,format="PNG")
    r=decode_qr_bytes(buf.getvalue()); assert r["payload"]=="https://example.com/login"
