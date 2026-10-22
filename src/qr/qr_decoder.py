import base64,binascii,numpy as np,cv2
from src.exceptions import QRDecodeError,UnsupportedFileTypeError
from config.settings import MAX_QR_IMAGE_SIZE_MB,MAX_QR_PIXELS
def _variants(img):
    """Yield progressively more aggressive pre-processings of a grayscale image."""
    h,w=img.shape[:2]; yield img
    stretched=cv2.normalize(img,None,0,255,cv2.NORM_MINMAX)           # low-contrast QR
    yield stretched
    yield cv2.threshold(stretched,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
    yield cv2.createCLAHE(clipLimit=3.0,tileGridSize=(8,8)).apply(img)
    yield cv2.adaptiveThreshold(stretched,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,5)
    if min(h,w)<200:                                                    # tiny QR
        up=cv2.resize(stretched,None,fx=8,fy=8,interpolation=cv2.INTER_NEAREST); yield up
        yield cv2.threshold(up,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
    if max(h,w)>1600:
        s=1600/max(h,w); yield cv2.resize(stretched,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    yield cv2.GaussianBlur(cv2.resize(stretched,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),(3,3),0)   # blurred QR
    k=np.array([[0,-1,0],[-1,5,-1],[0,-1,0]],np.float32); yield cv2.filter2D(cv2.resize(stretched,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),-1,k)
_ROT=(None,cv2.ROTATE_90_CLOCKWISE,cv2.ROTATE_180,cv2.ROTATE_90_COUNTERCLOCKWISE)
def _scan(img):
    """Return list of (sort_key,payload) for every QR code decodable in this image."""
    found={}
    detectors=[cv2.QRCodeDetector()]
    if hasattr(cv2,"QRCodeDetectorAruco"): detectors.append(cv2.QRCodeDetectorAruco())
    for det in detectors:
        try:
            ok,vals,pts,_=det.detectAndDecodeMulti(img)
            if ok:
                for v,p in zip(vals,pts):
                    if v and v not in found: found[v]=(float(p[:,1].min()),float(p[:,0].min()))
        except cv2.error: pass
        if found: continue
        try:
            v,p,_=det.detectAndDecode(img)
            if v and p is not None: found[v]=(float(p[...,1].min()),float(p[...,0].min()))
        except cv2.error: pass
    return found
def decode_qr_bytes(data):
    if not data or len(data)>MAX_QR_IMAGE_SIZE_MB*1024*1024: raise UnsupportedFileTypeError("QR image is empty or exceeds size limit")
    try: img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_GRAYSCALE)
    except cv2.error: img=None
    if img is None: raise QRDecodeError("Invalid image")
    if img.shape[0]*img.shape[1]>MAX_QR_PIXELS: raise UnsupportedFileTypeError("QR image dimensions exceed the allowed limit")
    img=cv2.copyMakeBorder(img,40,40,40,40,cv2.BORDER_CONSTANT,value=int(img[0,0]))   # quiet zone for tightly-cropped codes
    found={}
    for v in _variants(img):
        for rot in _ROT:
            cand=v if rot is None else cv2.rotate(v,rot)
            for val,key in _scan(cand).items(): found.setdefault(val,key)
        if found: break
    if not found: raise QRDecodeError("No readable QR code detected")
    # order multiple codes top-to-bottom, left-to-right (deterministic); rotation-independent for single codes
    payloads=[k for k,_ in sorted(found.items(),key=lambda kv:(round(kv[1][1]/20),kv[1][0]) if len(found)>1 else (0,0))]
    if len(payloads)>1: payloads=sorted(found,key=lambda k:(found[k][1],found[k][0]))
    return {"payload":payloads[0],"all_payloads":payloads,"detected":True,"count":len(payloads),"decoder":"OpenCV QRCodeDetector"}
def decode_qr_base64(b64):
    try: raw=base64.b64decode(b64,validate=True)
    except (binascii.Error,ValueError,TypeError) as e: raise QRDecodeError("Invalid base64 QR image") from e
    return decode_qr_bytes(raw)
