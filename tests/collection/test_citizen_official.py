from src.collection.citizen_official import gallery_ids, tile_references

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
