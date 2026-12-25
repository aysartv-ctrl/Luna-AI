from io import BytesIO

from PIL import Image, ImageMath

from app.pillow_guard import MAX_IMAGE_PIXELS, apply_pillow_guards


def test_pillow_guards_disable_tiff_and_imagemath():
    status = apply_pillow_guards()
    assert status["applied"] is True
    assert Image.MAX_IMAGE_PIXELS == MAX_IMAGE_PIXELS

    # Craft a minimal TIFF header so Pillow would otherwise select the TIFF plugin.
    crafted = BytesIO(b"II*\x00" + b"\x00" * 32)
    try:
        Image.open(crafted)
        opened = True
    except OSError as exc:
        opened = False
        assert "TIFF decoding is disabled" in str(exc)
    assert opened is False

    mode_i = Image.new("I", (1, 1))
    mode_i.putpixel((0, 0), -2147483648)
    divisor = Image.new("I", (1, 1))
    divisor.putpixel((0, 0), -1)
    try:
        ImageMath.lambda_eval(lambda args: args["a"] % args["b"], a=mode_i, b=divisor)
        raised = False
    except RuntimeError as exc:
        raised = True
        assert "ImageMath is disabled" in str(exc)
    assert raised is True


def test_tiff_uploads_are_rejected(client):
    response = client.post(
        "/api/files",
        files={"file": ("scan.tiff", b"II*\x00" + b"\x00" * 32, "image/tiff")},
    )
    assert response.status_code == 400


def test_invoice_pdf_still_renders_without_embedding_images(client):
    invoice = client.post(
        "/api/business/invoices",
        json={
            "customer_name": "Guard Customer",
            "currency": "USD",
            "lines": [{"description": "Guard item", "quantity": 1, "unit_price": 10}],
        },
    ).json()
    pdf = client.get(f"/api/business/invoices/{invoice['id']}/pdf")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
