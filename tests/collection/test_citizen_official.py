from PIL import Image

from src.collection.citizen_official import gallery_ids, on_white, tile_references

GRID = ('<a data-testid="sf-product-tile-BN0266-07E" href="/x"></a>'
        '<a data-testid="sf-product-tile-AT8300-58L" href="/y"></a>'
        '<a data-testid="sf-product-tile-BN0266-07E" href="/x"></a>')
PAGE = ('<img src="https://citizenwatch.widen.net/content/zzzzrelated/webp">'
        '<div data-testid="sf-image-gallery">'
        '<img src="https://citizenwatch.widen.net/content/aaaa1/webp"><img src="https://citizenwatch.widen.net/content/bbbb2/webp">'
        '<img src="https://citizenwatch.widen.net/content/aaaa1/webp"><img src="https://citizenwatch.widen.net/content/vid/mp">')


def test_tiles_are_unique_references_in_order():
    assert tile_references(GRID) == ["BN0266-07E", "AT8300-58L"]


def test_gallery_ids_come_from_gallery_only_without_repeats_or_video():
    assert gallery_ids(PAGE) == ["aaaa1", "bbbb2"]
    assert gallery_ids("<html></html>") == []


def test_transparent_background_becomes_white():
    photo = Image.new("RGBA", (2, 1), (0, 0, 0, 0))
    photo.putpixel((1, 0), (10, 20, 30, 255))
    flat = on_white(photo)
    assert flat.mode == "RGB"
    assert [flat.getpixel((0, 0)), flat.getpixel((1, 0))] == [(255, 255, 255), (10, 20, 30)]
