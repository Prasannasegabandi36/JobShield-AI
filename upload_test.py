from streamlit.testing.v1 import AppTest
from PIL import Image, ImageDraw, ImageFont
import docx, io
from reportlab.pdfgen.canvas import Canvas

im = Image.new("RGB", (1400, 600), "white")
ImageDraw.Draw(im).multiline_text(
    (50, 100),
    "Data Analyst Internship\nPay registration fee 999 and send your OTP.",
    font=ImageFont.truetype("DejaVuSans.ttf", 46),
    fill="black",
)
for ext in ("pdf", "png", "docx", "txt", "scan", "broken"):
    b = io.BytesIO()
    if ext == "pdf":
        c = Canvas(b)
        c.drawString(
            25,
            640,
            "You have been invited for a technical interview for the Analyst internship. No registration fee.",
        )
        c.save()
    elif ext == "docx":
        d = docx.Document()
        d.add_paragraph("Send your OTP for verification.")
        d.save(b)
    elif ext in ("scan", "png"):
        im.save(b, format="PDF" if ext == "scan" else "PNG", resolution=150)
    else:
        b.write(b"Send your OTP for verification.")
    a = AppTest.from_file("app.py", default_timeout=40).run()
    a.radio[0].set_value("Upload file").run()
    a.file_uploader[0].upload(
        "file." + ("pdf" if ext in ("scan", "broken") else ext), b.getvalue()
    ).run()
    assert not a.exception
    if ext == "broken":
        assert a.warning and a.button[0].disabled
    else:
        a.button[0].click().run()
        assert not a.exception
        assert a.success if ext == "pdf" else a.error
    print(ext, "passed")
